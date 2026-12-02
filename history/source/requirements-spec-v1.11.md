# **Project and Portfolio Management Service**

## *Requirements and Functional Specification*

Version 1.11 · Review remediation and build decisions · 13 November 2026

An internal web service for one organisation to capture projects and manage project and operational tasks. The first delivery priority is creating a project and managing its tasks on a Kanban board.

The confirmed reporting scope remains: three dashboards, four reports, Summary/Detailed PDFs and filtered CSVs. This revision adds a concrete Kanban interaction contract, all 44 review dispositions and the Increment 2 decision gate. New product and engineering choices remain Proposed until approved.

Review position: 10 High findings require approved dispositions before Increment 2\. Recording a recommendation is not approval or evidence of a completed application test. See sections 33–39 and the accompanying build pack.

# **1 Purpose, scope and requirement status**

| Status | How to use this document |
| :---- | :---- |
| C · Confirmed | An explicit user decision, including the accepted permissions model. Implement and verify these behaviours. |
| P · Proposed | A functional default or engineering interpretation for review. It is not an additional user-approved requirement. |
| O · Open | A configuration or design input still needed. No value or technology choice is implied. |

**SC-01  C.** Serve people within one organisation. There is no existing tool to migrate from.

**SC-02  C.** Provide one combined project list, a board per project, and team boards combining the team’s project tasks with operational tasks.

**SC-03  C.** Projects can span teams. Each task has one responsible team and may have multiple assignees with equal responsibility.

**SC-04  C.** Use the same columns on all boards: To Do, In Progress, Blocked and Done. The normal flow is To Do → In Progress → Done.

**SC-05  C.** Make information visible to service users by default, with restricted projects granting access to named people or selected teams.

P: Operational work and team-board entry need an explicit exception to the broad visibility default. AC-17/AC-18 propose team-member Contributor/admin access; DEC-01 must be decided before Increment 2\.

**SC-06  C.** Use Okta sign-in. Automatically create the service profile at the first successful sign-in of a user assigned to the application in Okta.

**SC-07  C.** Deploy on an existing Linux server or VM; Docker containers are supported.

**SC-08  C.** Provide a polished, responsive web application with straightforward maintenance, updates and deployment.

## **First release boundaries**

Named portfolios are deferred; the combined project list provides the initial portfolio overview. Comments and discussion are the extra task feature selected. Project dates and project priority are confirmed. Task due dates, task priority, attachments, labels, checklists, dependencies and effort estimates have not been requested.

Budgets, resource planning, timesheets, external guests and other integrations remain outside the agreed release. Overall health ratings, historical comparisons, scheduled reporting and saved personal views are outside the first reporting release.

# **2 Projects, progress, risks and issues**

**PR-01  C.** Provide a combined list of all projects the current user can view, and allow work from several teams within each project.

**PR-02  C.** Support the project information below. Supporting a field does not make it mandatory at creation; the proposed validation rules are separate.

| Information | Basis | Field behaviour / proposed default |
| :---- | :---: | :---- |
| Name and description | P | Require a nonblank name; description is optional. These are the proposed baseline fields. |
| Accountable owner | C | One owner. The creator is the initial owner under the accepted permissions model. |
| Start and target dates | C | P: Both optional, date-only values; target cannot precede start when both are present. |
| Project priority | C | P: Low, Medium, High; default Medium. |
| Manual project status | C | C: Planned, Active, On Hold, Completed, Cancelled. P: Default initial status Planned. |
| Written progress update | C | P: Store dated, authored updates and show the latest on the project detail page. |
| Risks and issues | C | Individual tracked records belonging to the project; proposed fields below. |
| Visibility and access | C | Organisation-visible by default; restricted when selected, with person and/or team grants. |

**PR-03  C.** Show the manually maintained project status and task counts for To Do, In Progress, Blocked and Done in the combined project list.

Task completion does not set the project status. Finishing every task must not automatically mark the project Completed. A percentage-complete formula is unagreed. C: Reporting uses existing project information without an overall health rating.

**PR-04  C. Support projects involving several teams while retaining one responsible team on each task.**

PR-04.P  P. Infer participating teams from the project’s tasks; do not require a separate project-team roster.

**RI-01  C.** Keep each risk or issue as its own tracked record with its own details. Owners and administrators manage these records.

## **Proposed risk and issue record**

P: Use a common record type with ID, project, kind (Risk or Issue), title, description, optional responsible person, status (Open, In Progress, Closed), action notes and created/updated metadata. Require the project, kind and a nonblank title; default status Open. A selected responsible person must be active and able to view the project.

P: Record risks and issues separately from tasks. They do not appear as Kanban cards or increase task counts. No likelihood, impact, scoring matrix or automatic conversion from a risk into a task is assumed.

## **Project update history**

P: Each progress update records author, immutable publication time and text. PUB-01–PUB-03 propose controlled correction/withdrawal with administrator-only revisions, replacing the earlier corrections-as-new-entries proposal. Genuine new updates append records; corrections preserve freshness. Publishing never changes project status, priority or dates.

# **3 Tasks, boards and discussion**

**TK-01  C.** Support project tasks and operational tasks. A project board shows that project’s tasks across teams; a team board shows its project tasks and operational tasks together.

**TK-02  C.** Give every task exactly one responsible team. A task is not jointly owned by several teams.

**TK-03  C. Allow multiple assignees with equal responsibility.**

TK-03.P  P. Allow zero assignees. Newly selected people must be enabled Contributors/admins with task access. Project-task assignment does not require membership of the responsible team. Operational assignment follows the proposed AC-17 team rule; existing ineligible references remain recorded and are flagged under ON-02/ON-03.

| Task data | Basis | Rule |
| :---- | :---: | :---- |
| Identifier and title | P | Stable ID and required nonblank title. |
| Description | P | Optional task details. |
| Responsible team | C | C: Exactly one team on every persisted task. P: Explicit/contextual team selection at creation follows KX-06; no task may be saved without it. |
| Assignees | C | Multiple equal assignees; P: zero or more, with duplicate assignments prevented. |
| Project link | P | Zero or one project; an operational task has no project link. |
| Task status | C | To Do, In Progress, Blocked or Done; P: initially To Do. |
| Comments | C | Discussion attached to the task; details below. |
| Archive / metadata | C / P | Archive rights are agreed. P: separate archive flag, timestamps, actors and revision number. |

**KB-01  C.** Provide a board per project, and apply the same four workflow columns to every board.

**KB-02  C. A team board contains tasks whose responsible team is the selected team, with project and operational origins together.**

KB-02.P  P. Apply canonical entry and row visibility rules AC-04/AC-17/AC-18. Display each permitted task once; person assignments do not determine its team-board membership.

**KB-03  C.** Represent blocked work by placing its card in a separate Blocked column.

## **Proposed board behaviour**

P: A task has one canonical status and discussion, regardless of which board is used. Permit transitions between any of the four states, including reopening Done. Leaving Blocked requires choosing a destination; no automatic return state is assumed.

P: KX-01–KX-09 specify layout, filters, stable entry-time ordering, bounded Done display, creation, task detail and non-drag movement. They replace recently-updated card ordering. Task priority, manual ranking and work-in-progress limits remain unselected.

**CO-01  C.** Contributors/admins with task access may comment. Authors may edit their own comments; administrators may hide comments while retaining records. Portfolio viewers cannot access task discussions or comment.

P: Use plain-text comments with author, timestamp and edited marker. Authorised task readers see a placeholder for hidden comments; retained text is administrator-only. Comment-author editing still requires current role and task access. NT-01–NT-03 propose in-app notifications; threads, mentions, email and push are outside that proposal.

# **4 Canonical permission catalogue**

C: Existing role and action decisions are preserved in the C rows below. P rows identify unresolved implementation or product policies. This is the canonical policy source; other sections describe workflows and refer here. A proposal cannot override a confirmed rule until its linked decision is recorded.

| Policy / basis | Actor, resource and action rule |
| :---- | :---- |
| AC-01 · CAdmission and role | Assigned Okta users receive a Portfolio viewer profile at first successful sign-in. Service administrators grant Contributor access locally. Admission, membership and project grants never confer a higher role. |
| AC-02 · CPortfolio viewer reads | Read permitted project overview/details, progress updates, risks/issues and project task aggregates. Deny task records, discussions, project/team boards and operational/team detail reports, including direct requests. No business-data writes. |
| AC-03 · CProject visibility | Projects are organisation-visible by default. A restricted project grants access to named people and/or selected teams, subject to role limits. Service administrators can access every project. |
| AC-04 · PVisibility evaluation | Owner access, named grants and membership of granted teams are additive. Project tasks/comments/updates/risks inherit project visibility, with role limits. Assignment or responsible-team membership alone never grants restricted-project access. Apply current suspension, role, grant and membership state at each protected request. Suspension and application-role restrictions take precedence over ownership, grants and membership; an owner must be an enabled Contributor/admin to exercise owner business-write powers. Preserve ineligible ownership for remediation without restoring rights. |
| AC-05 · CCreate project | Any Contributor/admin may create a project; the creator is its initial accountable owner. OPT-02 is an unapproved convenience amendment, not the current rule. |
| AC-06 · CCreate project task | A Contributor/admin who can view the project may create a task in it. Proposed lifecycle validation is separate in AC-19. |
| AC-07 · CCreate operational task | Contributor/admin is the required role; one responsible team is required. The previously unspecified destination-access condition is proposed in AC-17. Do not interpret this role rule as approving every team's operational access. |
| AC-08 · CEdit tasks and move cards | Any Contributor/admin who can view the task may edit it or change workflow state, regardless of assignment or team. The project-link exception in AC-15 overrides ordinary task editing; proposed lifecycle and operational transfer rules also need approval. |
| AC-09 · CTask discussion | Contributors/admins with task access may add comments. An author with that role and access may edit their own comments. Administrators may hide comments while retaining records. |
| AC-10 · CProject fields and updates | Only the project owner and service administrators manage project fields and written progress updates. Viewer read scope does not confer editing rights. |
| AC-11 · CRisks and issues | Only the project owner and service administrators manage risks/issues. A named responsible person is not thereby an editor. OPT-01 requires explicit approval to delegate limited fields. |
| AC-12 · COwner and project access | The project owner and service administrators manage project owner and access grants. Ownership is a project relationship, not an application role. |
| AC-13 · CProject archive/restore | The project owner and service administrators may archive or restore the project. Independent task/parent archive effects remain proposed. |
| AC-14 · CTask archive/restore | A Contributor/admin with task access may archive or restore the task. Archived state never broadens visibility. State-dependent edit restrictions are proposed separately. |
| AC-15 · CChange project link | Operational to project: target owner or admin. Project to operational: source owner or admin. Project A to B: owner of both projects or admin. Ordinary task edit permission is insufficient. This applies to every write path. |
| AC-16 · CUsers, teams and memberships | Service administrators manage local users, roles, teams and memberships. Administrators have global project management authority; automatic Okta group-to-team synchronisation is not selected. |
| AC-17 · POperational task access | Operational tasks, discussion and counts are visible only to Contributors who belong to the responsible team, and to service administrators. Creating or re-teaming operational work requires destination-team membership or administrator authority. Newly selected operational assignees must be enabled eligible members of that team. A project-link change still needs AC-15 and destination eligibility. |
| AC-18 · PTeam board/report entry | Only Contributor members of the selected team and service administrators may open its board, dashboard or team report. Then filter every project task by project visibility. Nonmembers retain access to permitted project tasks through project boards, search and My tasks; team membership never opens a restricted project. |
| AC-19 · PLifecycle and archived work | Apply LIF-01/LIF-02 to ordinary writes, with their explicit restore/access/ownership and published-content correction exceptions. Role permission alone does not bypass a closed or archived state. |
| AC-20 · PCorrect or withdraw publication | Project owner/admin may correct or withdraw published updates/risks under PUB-01–PUB-03. Only administrators may restore withdrawn publication or read retained previous/withdrawn bodies and full audit. Ordinary readers see currently published content only. |
| AC-21 · PPersonal work and notifications | Contributors/admins may use My tasks and their own in-app inbox. Every row, label and count requires current task access. No recipient may read another person's inbox. Search returns only the record types and fields allowed for the actor. |
| AC-22 · PActivity and retained audit | Task readers may read safe current-scope activity. Administrators may inspect full retained audit. Prior project/team labels and hidden text are never exposed through ordinary history when the reader lacks current authority. |

## **Applying the project-link exception**

C: AC-15 defines the three project-link cases. Every ordinary task-edit pathway remains subject to that action-specific authority.

P: Preserve task identity and discussion during an authorised project-link move; apply destination visibility and re-evaluate assignment eligibility. Show the destination scope before saving, especially when access broadens. Operational destination rules remain subject to DEC-01; current closed/archive state follows DEC-04.

## **Consequences of the accepted model**

C: Role grants, visibility grants and project ownership are distinct. AC-01–AC-16 preserve the accepted model. P: POL-01/POL-02 mandate one server enforcement boundary for these rules and every approved amendment.

# **5 Visibility, shared records and archives**

**VS-01  C. Apply the default/restricted project visibility in AC-03; project grants can name people, teams or both.**

**VS-02  C. Apply the viewer boundary and task-edit authority in AC-02/AC-08, including direct requests.**

**D-01  P.** Store one task record, status and comment stream. The project board and team board are views of the same record. A change made through one view appears in the other on its next refresh.

**D-02  P. Apply the additive visibility evaluation and inheritance in AC-04. The canonical catalogue defines role, grant, ownership and operational/team conditions; do not maintain a separate permission algorithm here.**

P: Use AC-04 for inherited project visibility and AC-17/AC-18 for the proposed operational/team boundary. All reads, writes, boards, choices and counts pass through POL-01. C: Viewers remain excluded from task records and boards under AC-02.

P: Apply local grant, role and membership changes at the next server permission check. Removing one grant leaves any other valid route intact. Removing the last route denies subsequent requests. Already delivered browser content cannot be recalled; the next load must omit it.

P: An owner transfer requires an active contributor/admin and preserves owner access. The previous owner loses owner-only powers and retains visibility through other valid routes. Preserve historical user references; an assignment never restores lost access or write privileges.

**D-03.C  C. Portfolio viewers may see project task counts without task access. Unauthorised projects remain excluded.**

D-03.P  P. Count each eligible task once, regardless of assignees or board appearances. Project totals use the project’s tasks; team totals use permitted tasks whose responsible team matches. Empty totals show zero. Label reader-specific team outputs Work you can access; never expose hidden-work counts.

## **Archive and restore rules**

**D-04  P.** Keep project and task archive flags separate from workflow status. Archive/restore rights follow section 4; the effects below are proposed defaults.

| Action or view | Proposed outcome |
| :---- | :---- |
| Archive a project | Exclude the project from unarchived lists/boards and its tasks from ordinary counts. Preserve task archive flags and workflow. LIF-02 defines the proposed read-only state and explicit exceptions. |
| Archive a task | Remove that task from active boards and counts. Preserve its project link, status, comments and assignments. |
| Restore a task | Clear its own archive flag. It stays absent from active boards while its parent project remains archived. |
| Restore a project | Include it in active views again. Only tasks without their own archive flag return to active boards/counts. |
| Browse archived work | Provide an archived view under current visibility. Ordinary edits are disabled under LIF-02, with explicit restore/access/ownership and published-text correction exceptions. No permanent deletion or automatic archive schedule. |

**D-05  P. Use optimistic checks for replacement detail edits; append genuinely new comments/updates. CON-01 proposes separate workflow/scope checks for narrow card moves so unrelated detail edits do not cause conflicts. Reject stale conflicting writes atomically with useful reload feedback. Published-text corrections follow PUB-01/PUB-02.**

# **6 Okta sign-in and user lifecycle**

**AU-01  C.** Use Okta as the organisational sign-in provider.

**AU-02  C.** An assigned Okta user is admitted automatically at the first successful sign-in and receives a service profile. No separate service invitation or admission approval is required.

**AU-03  C.** Maintain application teams and team memberships locally, managed by service administrators. Automatic group-to-team synchronisation is not selected.

## **Proposed integration and sign-in sequence**

P: Use an Okta-hosted redirect with OpenID Connect and the Authorization Code flow for the web application. This is a proposed integration choice; Okta is the confirmed provider. Okta recommends hosted redirect for most integrations. \[1\]

* Start sign-in through a maintained OIDC integration library. The configured Okta application controls which users are assigned access; confirm the organisation’s sign-on policy in deployment.  
* On return, validate the authentication response before admitting the user. Verify token signature and expected issuer, audience, expiry and nonce; also validate the request/response state. Do not treat an unverified token payload as proof of identity. \[2\]  
* P: ID-01 requires exact validated issuer/subject matching, database uniqueness and no email fallback in any lookup/create/update path. Email and display name remain mutable profile attributes. Review the chosen library’s defaults and run identity separation/concurrency checks. \[25, 26\]  
* C: Create a Portfolio viewer profile. Administrators grant Contributor access locally. P: Admission adds no administrator privilege, team membership or restricted-project grant; repeat/concurrent first sign-ins reuse the same profile.  
* Establish the application session after successful validation and profile handling. Check current local roles and project permissions when serving protected requests.

## **Administration and account changes**

P: Provision the initial administrator explicitly through controlled deployment configuration or an operator command. Do not give administrator privileges to the first person who signs in. Subsequent role changes must be administrator-controlled.

P: Retain references to people who authored comments or owned work after deactivation. Remove inactive users from new-assignment choices. Team creation, membership changes and user administration must preserve existing work references.

P: A suspended local profile cannot establish a new application session or use an existing session for protected requests. Check local state at both points; successful Okta authentication does not clear suspension.

## **Session end and offboarding remain deployment decisions**

P: Local sign-out ends the application session. Okta and application sessions are distinct; ending one does not automatically establish that the other has ended. \[4\] Do not promise that removing an Okta assignment instantly ends an existing application session.

P: Section 15 proposes a 30-minute idle limit, an 8-hour absolute limit, local logout and coordinated Okta unassignment plus local suspension. O: The organisation must confirm its session policy, offboarding ownership and required revocation window.

P: Use HTTPS, secure server-managed sessions and protected secret configuration. Do not store Okta passwords in the service. Sections 14 and 15 define proposed deployment and identity settings.

# **7 Proposed conceptual data model**

P: The following model translates the agreed behaviours into persistent records. Names are conceptual; PostgreSQL is the confirmed database choice in section 13\. A separately supported public API has not been selected. Confirmed relationships retain their meaning regardless of implementation details.

| Record | Key information and relationships |
| :---- | :---- |
| User | Stable ID; unique Okta issuer \+ subject; name, email and active/suspended state. Role: Portfolio viewer, Contributor or Service administrator. Preserve historical references. |
| Team | Stable ID, name and optional description. Referenced by tasks and access grants. Retire rather than delete referenced teams. |
| Team membership | Unique user/team pair. A person may belong to several teams. Membership is maintained locally. |
| Project | ID, name, description, owner ID, start/target dates, priority, manual status, visibility, archive flag and revision/actor/time metadata. |
| Project access grant | Project ID plus exactly one grantee: user or team. Enforce uniqueness for each project/grantee pair. |
| Task | ID, title, description, required team, optional project, workflow/archive state; detail, workflow and scope revisions; state-entered time. Proposed task activity is ACT-01. |
| Task assignment | Unique task/user pair. No lead-assignee flag or weighting; responsibility is equal. |
| Task comment | ID, task ID, author, body, revision, created/edited times, hidden flag and moderation actor/time. Retain hidden text securely. |
| Project progress update | ID, project, author, immutable progress\_published\_at, current text, correction metadata and withdrawn state. PUB-01–PUB-03 preserve protected revisions and freshness. |
| Risk or issue | ID, project, kind/title/description, optional responsible person, status/action notes and metadata. Proposed withdrawal/revision control follows PUB-01/PUB-03. |
| Application session | Server-managed user/session state, authenticated\_at, last\_user\_activity\_at and expiry/revocation under SES-01. Never log session secrets. |

## **Integrity rules**

* C: Each task has one responsible team, and a project can contain tasks from several teams. P: Multiple assignees do not multiply tasks or their counts.  
* P: A task belongs to at most one project. Both boards resolve to the same task ID. A permitted project/team change preserves discussion and historical assignments; new assignments must satisfy current eligibility and ineligible retained assignees are flagged without gaining access.

P: Add task activity, publication revision, personal notification and export-job records under ACT-01, PUB-01, NT-02 and JOB-01. The separate disclosure revision protects temporary outputs after permission or publication changes.

* P: Validate active targets for owner changes and active, eligible users for new assignments. After a project move, flag any now-ineligible existing assignees for authorised users without granting them access.  
* P: Use stable IDs, constrained status values, foreign-key integrity and transaction boundaries for related changes. Store event timestamps consistently and render them in the agreed display timezone; project dates remain date-only.  
* P: Retiring a referenced team blocks new assignments to it but retains existing records. Reassign its outstanding work before final retirement. No destructive cascading deletion of business records is proposed.

C: Section 13 records the selected application stack. P: Exact software versions, display timezone and field limits remain proposals in sections 13 and 17\. O: Confirm the host distribution, capacity and deployment settings.

# **8 User journeys and read operations**

P: These screens and operation boundaries describe an implementation of the agreed workflows. Implement them using the stack in section 13; endpoint layout and detailed client/server interactions remain implementation choices.

P: Add global search, fixed My tasks and in-app inbox journeys under FND-01, MY-01 and NT-01–NT-03; the everyday interaction baseline is in sections 33–34.

| Screen / journey | Expected interaction |
| :---- | :---- |
| Sign-in | Sign in through Okta; handle failure/denial. First successful assigned sign-in creates a Portfolio viewer profile. Administrators assign Contributor access locally. |
| Project overview | List permitted projects with owner, priority, dates, status and four task counts; active/archived views. Contributors create projects. Portfolio viewers may open project details. |
| Project details | Show project fields, progress updates and risks/issues. Portfolio viewers may read these. Owners/admins manage records, access grants and archive. |
| Project board | Contributors/admins use KX-01–KX-09 for permitted project tasks across teams: create/open/filter/move. Viewer exclusion follows AC-02. |
| Team board | Use AC-18 team entry and AC-04/AC-17 row visibility, then KX interaction rules. Identify project versus Operational origin; never reveal hidden project labels or counts. |
| Task details | KX-07 provides a stable task URL, editor, status, assignments, discussion and activity. Apply AC-08/AC-15 and proposed lifecycle conditions; Viewers have no access. |
| Administration | Administrators manage user roles/state, teams and memberships. Confirm the operator’s initial administrator setup separately. |

## **Read-operation contract**

| Operation | Inputs and response |
| :---- | :---- |
| List projects | Project list → permitted projects, status and counts. Viewer responses include aggregate counts without task records or links. |
| Read project / related records | Project ID → permitted fields, updates and risks/issues for all roles. Access-management data requires owner/admin authority. |
| Read project or team board | Contributor/admin plus project/team ID → permitted tasks by status. Reject Portfolio viewers, including direct requests. |
| Read a task / discussion | Contributor/admin with task access → canonical task and permitted comments. Reject Portfolio viewers even with a known task ID. |
| Get selectable people/teams | Action context → eligible targets. Expose no hidden project details through autocomplete or validation responses. |

## **Shared service rules**

P: Authenticate and authorise requests on the server; validate references against stored parent records. Enforce role/project rules on every route. Use consistent, non-disclosing responses for missing/inaccessible records. Paginate without changing totals and return IDs/revisions with editable records. Reject invalid or stale writes atomically; give authorised users useful errors.

# **9 Service write-operation contract**

P: These are logical operations; REST paths remain unselected. Actor permissions are confirmed in section 4\. Validation and responses below provide a proposed implementation contract.

| Operation | Actor, inputs and outcome |
| :---- | :---- |
| Create project | Contributor/admin submits name, optional fields and visibility. Set creator as owner; proposed initial status Planned and priority Medium. Return project ID/revision and empty board. |
| Update project / add progress update | Owner or admin submits fields and expected revision, or new update text. Validate dates/owner; change manual status only when requested. Return saved values or the appended update. |
| Manage project grants / owner | Owner or admin changes person/team grants or owner. Validate targets; apply the resulting access rules to subsequent requests. |
| Create task | Contributor/admin submits title, one team, optional project and eligible assignees. Use KX-06 contextual defaults; AC-06/AC-17 and LIF-01/02 determine eligibility. Proposed initial task state is To Do. |
| Update task / change status or team | Detail/team changes use appropriate revisions and current policy. Moves use the narrow workflow/scope revision operation CON-01. One canonical task updates board inclusion; no copying. |
| Change task project link | An actor owning every affected project, or admin, supplies destination/no project and expected revision. Enforce this within general updates too. Preserve ID/history; recompute access and board inclusion. |
| Add / edit comment | Contributor/admin with task access appends a comment. Its author may edit it with expected revision while retaining that role/access. Return saved text and metadata; mark edits. |
| Hide comment | Administrator identifies the comment. Hide its body from ordinary responses while retaining content and moderation metadata for administrators. |
| Create / update risk or issue | Owner/admin manages a risk/issue under AC-11, immutable project association and detail revision. PUB-01 adds proposed correction/withdrawal. OPT-01 is optional delegated editing and remains unapproved. |
| Archive / restore | Owner/admin acts on projects; contributors/admins with task access act on tasks. Set archive flags and recompute views using the independent parent/child rules. |
| Manage users, teams, memberships | Administrator submits changes. Prevent duplicate memberships, preserve references and apply local access changes on subsequent requests. Retire teams using the proposed integrity rule. |

## **Consistency and errors**

P: Commit each operation atomically. Distinguish validation failures and revision conflicts for authorised users; reject partial changes. General updates cannot modify administrator roles, ownership or project links without their own action checks.

P: Section 17 proposes field and pagination limits. O: Choose internal transport conventions and error codes during implementation. A separately supported public API is not a confirmed deliverable.

# **10 Acceptance criteria: core workflows**

Use these scenarios as implementation checks. C criteria verify agreed behaviours; P criteria verify the proposed design if adopted. Test with at least two teams, a cross-team project, an operational task and several users.

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-01 | C | Given an admitted contributor/admin, creating a project adds it to the combined list with a board. The creator is its initial owner. Portfolio viewers cannot create projects. |
| AT-02 | C | Given a project, its owner can record dates, priority, status and updates, and create risks/issues. An ordinary non-owner cannot change those project records. |
| AT-03 | C | Given a project with tasks in every column, the project list shows manual project status and counts for all four columns. Finishing all tasks does not change manual project status. |
| AT-04 | C | Given one project with tasks owned by Teams A and B, its board shows both sets. Each team board includes only its own tasks plus that team’s operational tasks. |
| AT-05 | C | Given a task, it has one responsible team and can have multiple equal assignees. There is no special lead-assignee privilege. |
| AT-06 | C | Given any project or team board, it uses To Do, In Progress, Blocked and Done. Moving a card into Blocked represents blocked progress. |
| AT-07 | C | Given a visible task, an unassigned contributor from another team can edit it and move its card. Team/assignment do not restrict editing. Portfolio viewers cannot write. |
| AT-08 | C | A contributor with task access can comment and edit their own comment. Another ordinary user cannot edit it; an admin may hide it while retaining it. Viewers cannot comment. |
| AT-09 | P | Given a project task on two boards, changing its status or adding a comment through one board produces the same saved task and discussion when either view is reloaded. |
| AT-10 | P | Given a task reassigned from Team A to Team B, it leaves A’s active board and appears on B’s next load. Its ID, project and comments remain unchanged. |
| AT-11 | P | Given one task with three assignees and two board appearances, project and relevant team totals count that task once each, not three or two times. |
| AT-12 | P | Given a separate risk/issue record, updating its status does not move a task or affect task counts. Appending a progress update preserves earlier entries. |
| AT-13 | P | Given a new task, it starts To Do and may be unassigned. An authorised user can reopen Done or choose any destination when leaving Blocked. |

## **First usable slice**

Create a project → create a task with a responsible team → display the project board → change task status → reload and verify persistence. Include server-side authorisation from the start. Add mixed team views, discussion and project reporting in subsequent increments.

# **11 Acceptance criteria: access and identity**

Use ordinary users, project owners and administrators as distinct test actors. Exercise protected operations directly as well as through the interface.

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-14 | C | Given a restricted project, named-user grants and team grants are supported. A service administrator can view and manage it without a separate project grant. |
| AT-15 | P | Given a user who is neither owner nor admin and has direct and team access, removing one route retains access. Removing the final route denies subsequent reads and writes, including direct task/comment requests. |
| AT-16 | P | Given an ungranted user, restricted project tasks do not appear on their team board, lists or counts. Being assigned a task or belonging to its responsible team does not grant project access. |
| AT-17 | C | A contributor who does not own every affected project cannot change a task’s project. Target owner can attach; source owner can detach; A → B requires both ownerships or admin. |
| AT-18 | P | Given a permitted project-link change, task identity/comments persist and destination visibility applies. The same authorisation check runs if the link is submitted within a general task update. |
| AT-19 | P | An owner transfer selects an active contributor/admin and gives them owner powers. A former ordinary owner loses those powers; any remaining visibility follows current grants. |
| AT-20 | C | Given a user assigned to the application in Okta, their first successful sign-in creates a service profile and admits them without a local invitation or manual admission approval. |
| AT-21 | P | Given the same validated issuer/subject, later sign-ins and concurrent initial callbacks resolve to one profile. Changing an email address does not create a second identity. |
| AT-22 | C / P | C: First-time admission creates a Portfolio viewer; an administrator grants Contributor access locally. P: No automatic team memberships, restricted grants or administrator privilege. |
| AT-23 | C / P | Given a user not assigned access in Okta, they cannot start a new application session. Invalid, expired or mismatched authentication responses do not admit a user. Existing-session revocation is tested separately against the chosen policy. |
| AT-24 | P | Given a local membership/grant/role change, the next check uses current permissions. Historical assignments do not restore access. A suspended user cannot establish a session or use an existing session for protected requests; Okta sign-in does not reactivate them. |

## **Access-control test boundary**

A hidden button is insufficient evidence of protection. For denied actors, repeat reads and writes using known record identifiers. Verify there are no restricted names, bodies or counts in responses. Test administrators’ explicitly accepted access separately from ordinary grant evaluation.

# **12 Lifecycle, reliability and delivery checks**

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-25 | P | Given a project with active and individually archived tasks, archiving the project removes all its tasks from active boards/counts. Task workflow and individual archive flags do not change. |
| AT-26 | P | Given an archived project, restoring a task alone does not return it to active boards. Restoring the project returns only tasks whose own archive flags are clear. |
| AT-27 | C / P | Given archived work, owner/admin can restore a project and contributors/admins with task access can restore tasks. Viewers cannot write; archive state does not broaden visibility. |
| AT-28 | P | Given two editors of the same revision, after one saves, the other’s stale write is rejected with a reload message. The first edit is not silently lost and no partial changes are committed. |
| AT-29 | P | Given a hidden comment, ordinary responses retain a placeholder without its body. The retained original is available to administrators, with moderation actor/time. |
| AT-30 | P / O | Given the agreed deployment policy, logout and user offboarding revoke application sessions within that policy. A service restart preserves business records, and a backup restore is demonstrated. |

## **Proposed quality requirements**

* P: Preserve records across restarts. Back up the database/configuration, protect secrets and document a tested restore procedure. C: Meet the 24-hour RPO and four-business-hour RTO in section 16\.  
* P: Use HTTPS and protect state-changing requests and stored text with the controls appropriate to the selected stack. Do not log passwords, tokens, session secrets or restricted comment bodies. Record useful operational errors and access-administration events.  
* P: Support keyboard operation, labelled controls, clear focus and validation messages, and status changes without dragging. Section 17 proposes browser coverage, responsive layouts and WCAG 2.2 AA as the accessibility target.  
* C: Section 16 defines the recovery objectives, support hours and closure exclusions. The development team operates the whole service. P: Workload, performance and availability targets remain proposals. O: Supply annual excluded dates and agree incident-clock rules.

## **Proposed implementation sequence and decision gate**

GATE-I2  C. Settle all ten High review findings before Increment 2 begins. P: Section 37 defines decision/evidence requirements. Report architecture is agreed early; full report templates and outputs are delivered in later increments. All seven increments belong to the proposed first release.

| Increment · P sequence | Deliverable and verification focus |
| :---- | :---- |
| 1 · Executable foundation | Compose app/database; persistent model; development OIDC; Okta adapter; explicit administrator bootstrap; canonical authorization selectors; small fixture. A second developer starts/signs in locally; identity key and basic role/project deny cases pass. GATE-I2 is ready. |
| 2 · First usable project Kanban | Project/task creation; project board; task detail; status control and drag; stable ordering; selected board filters; selected search/My tasks basics; canonical permission checks and concurrency feedback. Include assignment notifications and activity for the task actions delivered in this increment. Create project and task, move it, reload persistence, use keyboard/narrow view and deny unauthorized direct requests. Run the atomic I2 catalogue. |
| 3 · Daily team working | Mixed team boards; comments; comment/status notification completion; task-change history; approved bulk actions and owner/assignee handover support. One shared task works across boards without duplicate counts; selected notifications respect current access; inactive ownership/assignment and bulk cases pass. |
| 4 · Project oversight and content lifecycle | Project overview, dates/status/counts; risks/issues and written updates; correction/withdrawal policy; owner/grant management; approved archive/closed-project rules. Owner/responsible-person boundaries and visible/withdrawn content cases pass; correction does not inadvertently refresh progress age. |
| 5 · On-screen dashboards and reports | Portfolio/project/team dashboards; four report views; five attention indicators; standard filters; current-state charts/tables and role-specific drill-through. Counts and flags reconcile; date boundaries and filter semantics pass; viewers receive only allowed aggregates/records. |
| 6 · PDF and CSV outputs | Chosen export worker; Summary/Detailed PDFs; four CSV mappings; current-permission download checks; bounded temporary output cleanup and rendering protections. Complete matching populations; no silent partial files; long narratives/large input/resource failures; revoked access and renderer-resource denial tested. |
| 7 · Pilot and production readiness | Real-Okta staging verification; network/TLS; selected session/offboarding policy; monitoring; deployment/rollback; backup recovery; agreed browser/accessibility/performance tests. Production inputs closed; restoration meets confirmed RPO/RTO; record actual execution evidence and accountable release acceptance. |

# **13 Application architecture and technology**

C: Adopt Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose on Linux. Keep one application with shared business rules. The internal development team builds with LLM/AI tools and maintains the service. P: Exact versions and detailed implementation choices below remain proposals.

| Component | Selected stack and proposed versions | Purpose |
| :---- | :---- | :---- |
| Language and framework | C: Python and Django.P: Python 3.14; Django 5.2 LTS. | Forms, validation, routing, sessions, database access and migrations in one application. |
| Page interaction | C: Django templates and HTMX.P: HTMX 2.x; focused JavaScript. | Update task editors, discussion and board sections without full-page reloads; add card dragging with a normal status control. |
| Visual styling | C: Tailwind CSS.P: Tailwind 4.x; reusable UI components. | Consistent typography, spacing, colours, cards and responsive layouts; compile styles into the release. |
| Database | C: PostgreSQL.P: PostgreSQL 18\. | Relational records, constraints, transactions and persistent application sessions. |
| Production web process | C: Gunicorn.P: Organisational HTTPS proxy or Nginx. | Serve the Django application on Linux using a production server. \[12\] |
| Deployment package | C: Docker Compose.P: Versioned application image. | P: Deploy the application and database on one supported VM; reuse the organisation’s proxy if available. |

## **Why this fits the first release**

The selected architecture supports the service’s records, permissions and Kanban workflows. HTMX can replace page sections with server-rendered HTML. Tailwind produces static CSS, so styling needs no separate Node service in production. Focused JavaScript handles card movement and focus behaviour. \[8, 9\]

P: Build a dedicated user interface with shared components. Centralise project visibility and action checks, including filtered queries and direct requests. Django supplies authentication building blocks but does not itself implement the application’s object-level permissions. \[7\]

## **Version and maintenance policy**

P: Pin supported patch releases, lock dependencies and name an upgrade owner. Django 5.2 remains a supported proposed baseline through April 2028\. Review published support dates at least quarterly and upgrade before expiry. Django 6.2 LTS is planned for April 2027; the announced annual cycle from January 2028 retires the LTS label, so do not rely on a perpetual next-LTS rule. Confirm the complete Python/framework/library version set before use. \[5, 6, 33\]

## **Remaining implementation choices**

The application products are agreed. Confirm supported versions and deployment settings during implementation. Resource sizing, the single-VM proposal, detailed product defaults and operating procedures retain their stated P or O status; stack selection does not approve them automatically.

# **14 Linux deployment and maintenance**

C: Deploy on Linux using Docker Compose. The development team operates the whole service. P: Use one VM and a documented release package. Docker documents Compose for single-server production deployment. \[11\]

| Setting | Requirement status and deployment input |
| :---- | :---- |
| Distribution | P: Use the organisation’s supported Linux standard. For a new host with no mandated standard, propose Ubuntu Server 26.04 LTS after container/tool validation; released 23 April 2026 with support into 2031\. Existing supported 24.04 hosts need not be upgraded solely for this project. O: Actual host approval. \[13, 34\] |
| Starting resource budget | P: Start with 4 vCPU, 8 GB RAM and 80 GB SSD. Validate against section 16, allowing for logs, images, growth and temporary restore space. |
| Processes | C: Gunicorn and Docker Compose. P: Web app, PostgreSQL, optional Nginx and a separate same-image export worker under JOB-01. Add private temporary export storage; configure restart/boot and service/error monitoring. |
| Installation and ownership | C: The development team owns the application, hosting, monitoring, backups and recovery. O: Name operators and arrange required host/Docker access. P: Patch the host under organisational policy and run the app as a non-root account. |
| DNS and network access | C: Application access is limited to the organisational network or VPN. P: The development team coordinates DNS and network controls with their owners. Preserve browser/server connectivity to Okta; confirm the hostname and rules. |
| HTTPS | P: Use the organisation’s proxy/certificate service where available; otherwise use Nginx with a trusted certificate. The development team coordinates certificate renewal. Expose the web endpoint; keep database access private. |
| Persistent storage | P: Store PostgreSQL data in a named persistent volume on supported storage. Container replacement must preserve it. A volume survives container replacement but still needs independent off-host backups. \[21\] |

## **Deployment and update deliverables**

P: Keep one version-controlled repository, locked dependencies, database migrations, a release manifest and an operator runbook. Build frontend assets into the application release. Keep environment settings and secrets outside the image and repository; document how an authorised operator supplies them.

P: Test a release in a separate test environment, take a verified backup before a risky migration, deploy an immutable release tag, run controlled migrations and perform sign-in/task-movement checks. Document rollback limits: reverting the application image alone cannot undo an incompatible schema migration.

P: Schedule routine dependency and OS patch reviews monthly; prioritise urgent security fixes under organisational policy. Include backups, log rotation, health checks and certificate expiry in existing monitoring. A single VM provides no automatic application failover; planned maintenance can involve a brief interruption.

C: The development team owns application and hosting operations. P: Use repeatable builds across development, test and production, with separate configuration. Maintain Compose files and the runbook. O: Confirm the image registry, operator access and restart arrangements.

# **15 Okta configuration and session policy**

C: Users assigned to this application in Okta are admitted automatically and receive a local profile at their first successful sign-in. Teams and project grants remain locally administered. The settings below are proposed implementation details.

| Setting | Proposed configuration |
| :---- | :---- |
| Application integration | OIDC Web Application with Okta-hosted redirect sign-in and Authorization Code flow; use PKCE where supported by the chosen maintained integration library. Keep confidential client credentials on the server. \[1, 17\] |
| Issuer | Use the built-in org authorization server for this sign-in and local-session design, unless the Okta administrator requires otherwise. Obtain the exact issuer/discovery configuration from IT; do not assume /oauth2/default. \[16\] |
| Scopes and token use | Request openid, profile and email. Validate the ID token through the integration library. Use local application sessions for this web service; org-server access tokens are not this application’s API access tokens. \[2, 16\] |
| Redirect addresses | Register the exact HTTPS callback, for example https\://projects.example.org/auth/oidc/callback/. If Okta logout is enabled, also register its return address, for example https\://projects.example.org/signed-out/. These hostnames are examples only. |
| Assignments and environments | Assign an approved Okta group or named users for admission. Use separate test/production registrations and secrets. C: Contributor access is assigned locally by administrators; app assignment does not grant it. |
| MFA and credentials | Apply the organisation’s Okta sign-on/MFA policy. Use Okta for user authentication and protect local administrator bootstrap. Do not add ordinary local-password sign-in. |
| Application session | P: Server-managed session; 30-minute inactivity and eight-hour absolute defaults pending approval. Implement SES-01 two-clock middleware; background refresh/polling never counts as activity. Secure HTTP-only cookies and CSRF protection. |

## **Logout and offboarding**

P: The normal sign-out action ends the local application session and shows a signed-out page. Leave the broader Okta session unchanged unless organisational policy requires otherwise; a subsequent sign-in may use existing SSO. Okta and local sessions are separate. \[4\]

P: The initial leaver process performs both Okta unassignment and local profile suspension. Once suspension is committed, the next protected request is denied, including requests using an existing session. Successful Okta authentication must not reactivate that profile. This is a proposed manual operating process, not automatic synchronisation from Okta.

O: The identity owner must approve that process, confirm the required revocation window and identify who performs it. If automatic revocation is required, design the supported integration explicitly. Obtain the real issuer, client settings, assignments, callbacks and secret-delivery method through the organisation’s normal channels.

# **16 Operating targets and recovery**

C: Support hours are Monday–Friday, 09:00–17:00 Europe/London, excluding the organisation’s observed bank holidays and Christmas closure. O: Supply annual excluded dates. P: Workload, resources, performance, availability and backup procedures remain proposals.

| Area | Target and requirement status |
| :---- | :---- |
| Representative workload | C: About 50 contributors, 200–300 portfolio readers and 20–30 active users combined. P: Test 350 accounts/30 mixed active users. Use 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board. |
| Page and board response | P: At least 95% of representative project-list, task-detail, initial board, search and My tasks loads complete within two seconds on the agreed LAN/VPN connection at the proposed workload. Measure browser-visible results, including an export running. |
| Write response | P: At least 95% of ordinary task edits, comments and moves receive saved acknowledgement within one second. Show pending/failure states. Test Okta sign-in and asynchronous exports separately. |
| Service availability | P: 99.5% per actual monthly support calendar. O: Service owner approves maintenance treatment/exclusions and the single-VM tradeoff. A full four-hour RTO recovery can meet recovery requirements but miss this objective; OPS-01 separates the measurements. |
| Recovery point objective | C: At most 24 elapsed hours of lost updates. P: Maintain a restorable recovery point no more than 24 hours old, allowing for export/transfer time. Monitor recovery-point age continuously through weekends/holidays and alert before the target is exceeded. |
| Recovery time objective | C: Restore usable service within four hours counted only inside the support window above; pause counting outside it. Include infrastructure, configuration, data, access reconciliation and verification. P: Start the clock when failure is detected. O: Confirm incident-clock rules. |
| Retention proposals | P: Backups 30 days; operational logs 30 days; security/access-administration logs 90 days. Retain business records and protected business revisions without automatic deletion initially. Notifications: proposed 90 days; temporary exports: 60 minutes. O: Information owner approves retention by data class. |

## **Backup and restore implementation**

P: Use an organisational backup service or, for this small database, PostgreSQL logical exports with reconstruction roles/configuration. Copy backups off-host to protected storage; encrypt as policy requires. Validate the schedule against the confirmed 24-hour RPO; daily execution alone is no guarantee. A live database-directory copy is not an adequate default backup. \[15, 22\]

P: Rehearse a clean restore before launch and quarterly. Check business records and the recoverable data timestamp against the confirmed RPO. Before reopening, invalidate restored sessions, reconcile later suspensions/roles/project/team grants and require fresh Okta sign-in. Include this work in the four-business-hour RTO.

## **Monitoring and capacity review**

C: The development team owns monitoring and recovery. P: Monitor service health, errors, disk, certificates and backups. Record annual excluded dates in the operating runbook, using Europe/London local time. Review growth and response times after the pilot; paginate views while preserving complete counts.

# **17 Product design and field limits**

**UX-01  C.** Provide a polished, responsive interface that is easy to use and straightforward to maintain.

P: Establish a small reusable design system for typography, spacing, colours, buttons, forms, cards and dialogs. Use clear status labels, project/operational identifiers, readable assignees, useful empty states and explicit saved/error feedback. Review project overview, board and task-detail designs before building all screens.

## **Responsive behaviour and accessibility**

P: Support desktop, tablet and phone layouts. At narrow widths, offer a column selector or grouped task list rather than compressing four columns. Preserve every core task action. Verify 320 CSS-pixel reflow, common phone/tablet/desktop widths and 200% zoom. Tailwind supports responsive styling, but component design and testing remain application work. \[23\]

P: Target WCAG 2.2 AA. Test keyboard operation, focus, labels, error handling, contrast and screen-reader announcements. Card dragging must have an equivalent “Move to” control usable by keyboard and simple click/tap; keyboard access alone does not satisfy the separate non-drag pointer requirement. \[18, 19\]

## **Browsers and time display**

P: Support the current and previous stable desktop Edge, Chrome, Firefox and Safari, plus the current Firefox ESR and current mobile Safari/Chrome. Verify against the actual managed device fleet. Bundle frontend assets with the release and use browser features compatible with the selected framework versions. \[10\]

P: Store event timestamps in UTC and display them in Europe/London by default, using daylight-saving-aware formatting and an explicit timezone label where useful. Keep project start/target dates as date-only values. Use unambiguous dates such as 13 Nov 2026; test daylight-saving boundaries. \[20\]

## **Proposed validation and loading limits**

| Input or view | Initial limit |
| :---- | :---- |
| Project name / team name | 200 / 100 Unicode characters. |
| Task or risk/issue title | 250 Unicode characters; nonblank. |
| Project, task or risk/issue description | 20,000 Unicode characters. |
| Comment / progress update / action notes | 10,000 Unicode characters per entry. |
| Lists and board columns | 50 records per page or initial column load; maximum 200 per request. Show visible totals and an explicit way to load more. |

P: Enforce limits consistently on the server and in the interface; report errors without silently truncating text. Pagination must not alter totals or permissions. Do not impose the planning workload as a business limit on projects, tasks or people.

# **18 Decisions and technical acceptance checks**

Version 1.11 preserves the confirmed business, reporting and recovery decisions. The 44-finding review adds corrections and proposals linked to decision IDs. Section 37 records the Increment 2 gate; new policies are not approved merely because the review identified a gap.

| Decision | Agreed decision and remaining input |
| :---- | :---- |
| Maintainer and stack | C: Python/Django, templates/HTMX, Tailwind, PostgreSQL, Gunicorn and Docker Compose. The development team builds with AI tools and owns the whole service. P: Versions and section 19 handover practices. |
| Hosting and access | C: Docker Compose on Linux; access only through the organisational network/VPN. P: One VM. O: Development team confirms distribution, resources, DNS/HTTPS, network rules, registry and operator access. |
| Identity operations | P: Proposed org issuer, Web Application, 30-minute idle/eight-hour maximum and coordinated suspension. O: Identity owner confirms settings, session policy, accountable operator and revocation window. DEC-06/DEC-09 separate these decisions. |
| Scale and recovery | C: 50 contributors, 200–300 readers; 20–30 active users combined. RPO 24 elapsed hours; RTO four business hours under the section 16 calendar. O: Annual excluded dates and clock rules. P: Workload tests and 99.5% availability. |
| Product and information policy | C: Viewer scope and local Contributor assignment (section 19). P: Design, WCAG 2.2 AA, browsers, timezone and field limits. O: Branding, device fleet and retention. |

## **Additional acceptance scenarios**

P: Apply these checks when the corresponding proposals are adopted. They supplement AT-01 to AT-30 and do not represent tests already run on an application.

**AT-31  P.** Complete project/task/comment/status journeys on the supported screen sizes, with keyboard and simple-pointer alternatives. Evaluate applicable WCAG 2.2 A and AA criteria.

**AT-32  P.** Test the section 16 dataset with 30 active users total across contributors and viewers, using realistic reads/writes and large/restricted boards. Verify response targets; idle sessions do not count as active load.

**AT-33  C / P.** P: A second operator deploys from the runbook; restarts/replacement preserve records and configuration. C: Use is permitted from the organisational network/VPN and denied from outside, even for an assigned Okta user.

**AT-34  C / P.** C: Verify at most 24 elapsed hours of data loss, and recovery within four supported business hours. P: Restore cleanly; check data/timestamps, invalidate restored sessions and reconcile later access changes before reopening.

**AT-35  P.** Verify idle/absolute session limits, logout scope and denial after local suspension. Background refresh does not keep an inactive session alive.

**AT-36  P.** Rehearse a versioned application update and its rollback or recovery path, including database-migration compatibility.

**AT-37  P.** Check field boundaries, Unicode input and pagination. No text is silently truncated; complete counts remain correct and hidden records remain hidden.

P: DEC-01–DEC-14 separate business defaults, technical designs and optional amendments. Before an increment, record each prerequisite’s selected option, approver, date and rationale. The confirmed one-team invariant is not an open choice; its creation UX/default is. Do not implement unresolved P/O behaviour as if agreed.

# **19 Audience roles and development handover**

## **Audience and role decisions**

C: About 50 people create projects/manage tasks and 200–300 may read the portfolio. The 20–30 concurrent-active-user estimate includes both groups. P: Test 350 distinct accounts, assuming the groups are additional, and 30 active users total with a realistic read/write mix.

C: AC-01–AC-16 are the sole permission catalogue for these audiences. P: Implementation views and acceptance cases must reference the canonical policy IDs; do not introduce independent conditions in this handover section.

C: Viewer-first admission and local Contributor promotion follow AC-01. P: ON-01 improves onboarding; ON-02 handles owner/assignee remediation. For planned role downgrades transfer ownership first; urgent suspension must never wait for transfer.

C: AC-02 defines viewer counts and denied detail surfaces. Apply it equally to navigation and direct requests. P: Viewer-facing blocked-project links use owner-authored project context under PUB-04.

## **Development and handover requirements**

**DEV-01  C / P.** C: The development team owns the application, hosting, monitoring, backups and recovery. P: Human maintainers review AI-generated changes before merge/release and verify behaviour with executed checks, following official AI-tool guidance. \[24\]

**DEV-02  P. A clean checkout starts app/PostgreSQL and the development-only OIDC provider through documented Compose configuration. LOCAL-01/02 define genuine local sign-in and production rejection. Provide deterministic small and scale fixture profiles (section 37), migrations and documented app/check commands.**

**DEV-03  P. Keep repository guidance and one canonical versioned requirements source with generated readable views. The v1.11 build pack includes section Markdown, a permission catalogue, decisions/findings and atomic acceptance cases. Do not independently edit Word and policy copies; regenerate them together. Version code, locks, migrations, checks and runbooks; exclude production secrets.**

**DEV-04  P.** Use small reviewable changes and tests derived from these acceptance criteria, prioritising access control, shared tasks, stale updates, identity and persistence. Record actual check results and maintain the deployment/restore runbook.

## **Additional acceptance scenarios**

**AT-38  C.** A Portfolio viewer can read the overview, project details, progress updates and risks/issues. All attempts to create, edit, comment, move, archive or administer business records are denied, including direct requests.

**AT-39  C / P.** C: Project/team grants do not confer Contributor rights. P: Downgrading to Portfolio viewer removes write access on the next request; ownership transfer and historical references follow the proposed policy.

**AT-40  P.** A developer unfamiliar with the original AI sessions can start the local environment and run the relevant checks from the repository instructions.

**AT-41  C.** A Viewer sees correct project task counts without task IDs/details. Project/team boards, task and discussion requests are denied. Restricted projects without a valid grant remain absent from lists, details and aggregates.

# **20 Dashboard audiences and decisions**

C: Provide the three dashboards and four reports. Use count cards, current-status bar charts, attention lists and sortable tables with accessible equivalents. Project access rules apply. P: Exact arrangement and fields are proposed in sections 26–30.

| View | Decision supported | Output detail and access |
| :---- | :---- | :---- |
| Portfolio | Which projects need attention, and what is the overall position? | For all admitted roles: permitted projects by lifecycle status and priority; dates, latest updates, risk/issue counts and the four task counts. Open a permitted project summary; Portfolio viewers receive no task or board links. |
| Project | What is the current position, what is blocked, and what must the owner address? | Project status, owner, dates, latest written update, risks/issues and task-state counts. Contributors/admins may open permitted tasks or the board. Project changes remain owner/admin actions. |
| Team | What work is waiting, underway, blocked or unassigned? | For contributors/admins: the responsible team’s permitted project and operational tasks, four state counts, blocked items and unassigned outstanding tasks. Links open the matching authorised task list or board. |

## **Dashboard presentation**

**DB-01  C. Provide count cards, attention lists and sortable details.**

DB-01.P  P. Place filters/refresh time above summaries; charts, attention items and table follow the proposed section 26 arrangement.

**DB-02  C. Use current project/task-state bar charts with accessible equivalents.**

DB-02.P  P. Project rows show owner, status, priority, dates, update date, risks/issues and four task counts.

**DB-03  C.** For open, unarchived projects, show the five independent indicators defined in section 21\. Display every applicable flag without combining them into an overall health rating or score.

**DB-04  C. Provide text/table equivalents with the same permitted chart information.**

DB-04.P  P. Use keyboard controls, labelled statuses and responsive layouts with every field reachable.

## **Confirmed reporting scope**

| Decision | Confirmed decision |
| :---- | :---- |
| DASH-01 Health | C: Existing project information; no overall health rating. |
| DASH-02 History | C: Current position only; no historical comparisons or analytics capture. |
| DASH-03 Delivery | C: On-screen reports and PDF/CSV downloads on demand; no scheduled reporting. |
| DASH-04 Coverage | C: Portfolio, project and team dashboards; all four report types in section 22\. |
| DASH-05 PDF detail | C: Choose Summary or Detailed at PDF generation; both options are included. |
| DASH-06 Filters | C: Standard filters; export all matching permitted records; no saved personal views. |
| DASH-07 Lifecycle | C: Planned, Active, On Hold, Completed and Cancelled; maintained manually. |
| DASH-08 Attention | C: Past target; 30-day targets; blocked; no update; update older than 14 days. |
| DASH-09 Presentation | C: Count cards, current-state bars, attention lists and sortable detail tables. |

# **21 Metric definitions and counting rules**

C: Attention flags apply to permitted, unarchived projects in Planned, Active or On Hold, after filters. Completed/Cancelled projects receive none of these flags. P: Other reports default to unarchived projects/tasks, with archived-parent tasks excluded. Risk labels and remaining calculation details retain their proposed status.

| Metric | Confirmed rules and proposed calculation detail |
| :---- | :---- |
| M-01 Projects by status | C: Use Planned, Active, On Hold, Completed and Cancelled. Open means the first three states. P: Count distinct project IDs by current manual status. An unarchived project is not necessarily Active. |
| M-02 Past target | C: Flag an eligible project whose target date is before today. A target of today is not past target. Missing targets satisfy neither date flag; show “No target recorded” as missing data, not a sixth attention flag. |
| M-03 Upcoming targets | C: Flag an eligible project with a target from today inclusive through today \+ 29 calendar days: \[today, today \+ 30 days). Display the actual window. The 30-day horizon is confirmed. |
| M-04 Blocked work | C: Flag an eligible project with at least one Blocked task; count the project once even when several tasks are blocked. P: Exclude archived tasks and count distinct eligible task IDs for task-level blocked totals. |
| M-05 Update freshness | C: Separate No written update from Update older than 14 days; task/grant edits do not refresh it. P: Use latest non-withdrawn progress\_published\_at; corrections preserve it. Stale means timestamp \< now minus 14 × 24 hours; exactly 14 days is not older. |
| M-06 Risks and issues | P: Count separate published Risk and Issue records in Open/In Progress; exclude Closed and withdrawn records. Proposed vocabulary and publication rules need approval. Severity/scores are outside the selected fields. |
| M-07 Tasks by state | P: Count each eligible task once in its confirmed workflow state. Outstanding means To Do/In Progress/Blocked. Done/total are counts, not project completion. A future ratio is N/A when no tasks exist. C: Four workflow labels and manual project lifecycle remain agreed. |
| M-08 Team work | P: Split eligible work into project/operational origin. Unassigned outstanding means zero stored assignees and not Done; needs\_active\_assignee is separate (ON-03). Counts do not imply capacity. C: Task/team detail is unavailable to Viewers. |

## **Filters and totals**

**DB-05  C / P. C:** Provide standard filters relevant to each report: project owner, lifecycle status, priority and target-date range; team reporting also supports team, project, task state and project/operational work. P: Archive controls, exact field mapping and filter defaults remain proposals. Count distinct records; multiple assignees, board appearances and teams must not multiply task or portfolio totals.

**DB-06  P.** If a portfolio team filter is added, define it as projects with an eligible task owned by that team; display whole-project task totals and label that scope. Team dashboards show only the selected team’s contribution. Team-group project counts overlap and must not be summed into a portfolio total.

P: Use Europe/London as the reporting timezone for date boundaries. Update age uses elapsed time; the support calendar does not pause it. C: Flags may overlap, so their counts must not be summed as distinct projects. Date filters do not reconstruct earlier states; reporting remains current position only.

# **22 Report outputs and interaction**

C: Include all four report types below, using current information, standard filters and on-demand PDF/CSV downloads. P: Exact fields and layout remain proposals except the PDF content choices in section 23\. Each output should identify generation time, filters and permitted scope. Date filters select current records.

| Confirmed report | Purpose and proposed field detail |
| :---- | :---- |
| Portfolio status | One row per permitted project: owner, lifecycle status, priority, target date, latest update date, task-state counts and separate unresolved risk/issue counts. Suitable for portfolio review and spreadsheet analysis; no overall health rating. |
| Project summary | One project’s purpose, owner, dates, lifecycle status, latest written update, task-state counts and unresolved risks/issues. This report supports either PDF detail option; its name does not limit it to the Summary option. No overall health rating. |
| Risks and issues | Permitted records grouped by project and kind, with title, responsible person, status and action notes. Provide filters for kind/status/project/owner; severity-based sorting requires a later data-field decision. |
| Team work | For contributors/admins: task counts by state and origin, plus permitted blocked and unassigned work. Include team, project/operational origin, task title/state and assignees only where the recipient can read tasks. |

## **Formats and export behaviour**

**RP-01  C / P. C:** Provide standard filters, sortable dashboard detail tables and exports of every matching permitted record across pages. P: Other report tables also support sorting, consistent totals and authorised drill-through. Viewers may open project summaries, updates and risks/issues; tasks, boards and discussions remain inaccessible.

**RP-02  C / P. C:** Provide on-demand PDF reports with a Summary or Detailed choice and CSV downloads for analysis. Both PDF options and CSV include the full matching permitted population. P: Preserve Unicode/dates and protect CSVs from formula execution; use readable PDF columns, repeated headings and page numbers. Section 23 defines content options.

**RP-03  P. Apply current scope at generation/publication/download. JOB-01–JOB-05 propose asynchronous generation, short-lived private output and invalidation; no permanent report archive. Viewer exports retain only permitted project/update/risk/aggregate fields. Report-specific limits require benchmark approval; all-matching scope remains confirmed.**

**RP-04  C.** Reporting is user initiated. Scheduled report generation and delivery are outside the first reporting release. Recipient lists, delivery schedules and automated distribution are not release requirements.

## **Refresh and empty states**

**RP-05  P / C. P:** Refresh on opening a report, changing a filter or selecting Refresh. Show generation time and clear loading/error states; failed refresh must not label old data as current. Distinguish zero results, missing data and permission denial. Automatic polling remains proposed. C: Saved personal filter views are outside this release.

# **23 PDF content and export rules**

**PDF-01  C.** At PDF generation, offer Summary and Detailed. Both use the same report scope and filters, including every permitted matching record. The unresolved lists below apply to project-summary sections. The separate Risks and Issues report includes all records selected by its filters, including closed records if selected.

| PDF option | Confirmed content |
| :---- | :---- |
| Summary | Project sections: key fields, dates, task counts, a labelled latest-update extract with its date, and a compact unresolved risk/issue list. Risks and Issues report: concise entries for every matching record, under its selected filters. |
| Detailed | Applicable summary fields plus the full latest update and its date, and full descriptions/action notes for the included risks/issues. Project-summary sections include unresolved risks/issues; the separate register follows its filters. Text may continue onto additional pages. |

## **Content and layout rules**

**PDF-02  C / P. C:** The PDF detail choice changes presentation, not record scope or permissions. It does not request earlier updates or task discussion. Detailed text must not be silently truncated. P: Keep project narratives in project sections rather than repeating them for every team task. Report-specific PDF layouts and CSV columns remain proposals.

**PDF-03  P.** For Summary, propose a literal extract of up to 500 Unicode characters, shortened to a word boundary when needed and labelled as an extract. Add an ellipsis only if text is omitted. Use the saved wording rather than an automatically written paraphrase. Show “No update recorded” when absent; do not invent an update. Exact extract length remains proposed.

## **Filter behaviour**

**FL-01  C / P. C:** The standard filter set is confirmed in DB-05. P: Apply relevant filters consistently to the report table, counts and exports. Combine different filter fields with AND; where multiple values in one field are supported, use OR. Propose inclusive target-date bounds, reject a reversed range and exclude undated targets only while a target-date filter is active. Missing targets remain visible without that filter.

P: Default to unarchived records, show applied filters, provide Clear filters and distinguish a filtered empty result from denied access. A report date range selects present records by their recorded dates. C: Do not provide saved personal views in this release.

## **Complete exports**

**EX-01  C / P. C:** PDFs and CSVs include all permitted records matching the selected report and filters, independent of screen page and page size. Summary must not become a first-page or top-items export. P: Retain one row or entry per report entity; show totals and generation time. If a size limit is reached, return an explicit explanation rather than a partial file presented as complete.

# **24 Current position reporting and data**

C: Report the current saved position. The first reporting release does not reconstruct prior states, compare reporting periods or provide team flow trends. It does not require analytics event capture, persisted project snapshots or snapshot schedules. Existing business records and their retention rules remain applicable.

| Current data source | First reporting release |
| :---- | :---- |
| Projects and tasks | Read current project fields and task states under the selected scope. Dates support present-day flags and current-record filters. Current Done counts do not describe how many tasks finished during an earlier week or month. |
| Updates and discussion | Preserve comments and metadata. PUB-01–PUB-03 propose controlled progress revisions and withdrawal; current summaries read the latest non-withdrawn publication time/text. Record audit is separate from historical analytics. |
| Archived records | An archived view reads the current retained project/task records under the proposed archive rules. It does not reconstruct their values at the archive date. Current permissions apply to archived records and exports. |

## **Current report data contract**

**CR-01  P.** Use a consistent current-data read for related cards, rows and totals. Include generated-at time, reporting timezone, metric/calculation version, filters, archive mode and the authorised scope. Distinguish the data state used by the report from later changes made by another user.

**CR-02  C / P. C:** Export all matching permitted records across pages. P: Apply permissions before aggregation/export and retain one project per portfolio row, one risk/issue per register row and one task per permitted team-detail row. List multiple assignees within a task row without duplicating task totals.

**CR-03  P. A download records current results at generation time and labels that time. Later values may differ. JOB-03/JOB-04 propose a private 60-minute handoff with disclosure revalidation; this is not historical reporting. Exact quotas/limits remain open pending measured engineering approval.**

## **Reporting features outside this release**

C: The former conditional history proposals RH-01–RH-03 are deferred by the current-position decision. Preserve comments, author/time metadata, existing records and the proposed written-update history. The following analytics are not first-release outputs.

| Deferred output | Boundary for this release |
| :---- | :---- |
| Period comparisons | No project snapshots, previous-period changes or reconstructed historical portfolio/team states. |
| Completion and flow trends | No completed-per-period, cycle-time, lead-time or time-in-progress charts. Current counts by workflow state remain available. |
| Blocked duration | No elapsed or cumulative blocked-time report. Current Blocked counts and permitted blocked-item lists remain available. |
| Historical delivery | No historical on-time-delivery rate. Current targets and the confirmed past-target flag remain available. |

# **25 Development and reporting acceptance**

**RP-06  P.** Implement one current-reporting layer in Django and PostgreSQL, reused by dashboards and PDF/CSV generation. Apply role/project filters before aggregation; return report/metric IDs, calculation version, generation time, filters, archive mode and results. No analytics snapshot subsystem or separate public API is required for this scope.

**RP-07  P. Use the same current-data state for cards/tables or refresh together; pagination never changes totals. POL-03 proposes no application report-result cache initially. Measure indexed PostgreSQL at the section 16 workload, including parallel export work. Introduce caching only after evidence and a reviewed invalidation design.**

## **Additional acceptance scenarios**

C criteria verify the selected reporting scope. P criteria verify proposed implementation details if adopted. These supplement AT-01 to AT-41 and describe future verification, not tests already run on an application.

**AT-42  P.** A task with three assignees appears on its project and team boards. Each relevant report counts one task. A project involving two teams appears once in the portfolio total; summed team project counts are not presented as a distinct total.

**AT-43  P.** A Portfolio viewer sees correct counts for permitted projects but receives no task IDs/details, team/operational reports or task drill-through. Restricted records and their names/counts/filter options remain absent without a valid project grant.

**AT-44  C / P. C:** Standard filters affect the selected report population; both PDF options and CSV include all matching permitted records across pages. P: With unchanged data and permissions, cards, charts, tables and exports reconcile. A role/grant change refreshes results; generation and download enforce the requester’s current scope.

**AT-45  C / P. C:** A target of today is not past target. Missing dates and missing written updates stay distinct; task or grant edits do not refresh a written update. P: Preserve zero-task handling and apply the agreed reporting timezone and elapsed-time interpretation.

**AT-46  P.** Archive/restore obeys the independent project/task rules and does not count as task completion. Team/project moves affect the next current report without duplicating tasks. Archived reports show current retained records, not the records as they stood on the archive date.

**AT-47  C.** Use existing project information without an overall health rating or score. Preserve manually maintained project status and five separate attention indicators. Completed, Cancelled and archived projects receive no attention flags, even if their targets or updates would otherwise qualify.

**AT-48  C.** Reporting exposes current position only: no prior-state selector, period comparisons, completion trends or duration analytics. Existing comments and permitted project-update records remain governed by their existing access and retention requirements.

**AT-49  C / P. C:** Users can generate Summary or Detailed PDFs and download CSVs on demand. Summary labels the latest-update extract and date; Detailed contains the full applicable latest update and unresolved risk/issue text, including content longer than one page. P: Verify permitted content, readable files, keyboard/narrow-screen use and visible refresh errors.

**AT-50  C.** Provide portfolio, project and team dashboards and the portfolio status, project summary, risks/issues and team-work reports under the agreed roles. Standard filters are available; saved personal view management and scheduled reporting are outside the first release.

# **26 Proposed dashboard layouts**

P: These layouts make the confirmed reporting scope concrete for review. The preview uses illustrative data; its spacing, sample content and field placement are not additional approved business rules. Each panel reads the same authorised, filtered current dataset.

| Dashboard | Proposed screen order and interaction |
| :---- | :---- |
| Portfolio | Header and project filters; cards for projects, open projects, project tasks and blocked tasks; project-status and task-state bars; five attention lists grouped by flag, each with its project count; sortable project table. A project may appear in several lists. Matching Completed/Cancelled projects remain in the chart/table. |
| Project | Project name, owner, manual status, priority and dates; applicable attention labels; four task-state cards and bar chart; latest written update; unresolved risks/issues. Contributors/admins may open permitted tasks/board. Viewer access stops at project details, updates, risks/issues and aggregate counts. |
| Team | Team selector plus project, task-state and work-type filters; four task-state cards and bar chart; project/operational task counts; blocked/unassigned lists; sortable matching-task table. Include all matching task states, not only exceptions. This view is for contributors/admins. |

## **Interaction and responsive behaviour**

P: Keep filters visible and show generated/refreshed time. Use two chart/attention columns when space permits and a single column on small screens; contain horizontal scrolling inside wide tables. Clicking a project opens its permitted summary. Selecting a card shows the filter applied; no hidden health score or automatic lifecycle change is introduced.

P: Place report actions beside the scope controls. Users choose the report, PDF or CSV, and a Summary/Detailed PDF option. Viewer choices omit team reports and task details. Preserve the full matching population through every export; section 27 defines the proposed common CSV conventions.

## **Acceptance scenarios for the selected rules**

**AT-51  C / P. C:** Support exactly the five agreed manual lifecycle labels. Task completion and attention indicators do not set project status. Initial status Planned remains a proposed creation default.

**AT-52  C / P. C: Exercise targets today, day \+29 and day \+30; missing updates; overlapping flags; several blocked tasks; and every lifecycle/archive state. A missing update is never also stale, consistent with confirmed M-05. P: Under elapsed-time ageing, verify exactly 14 days versus just older.**

**AT-53  C.** Provide count cards, current-state bar charts, attention lists and sortable tables. Accessible chart equivalents show the same permitted counts. Viewer drill-through never exposes tasks or boards; no trend or health-score output appears.

# **27 Portfolio report fields**

P: Field mapping for confirmed reporting choices; no new mandatory capture fields. One CSV row per permitted matching project, using the common prefix followed by table keys in order.

| Fields and CSV keys | Proposed definition and display rules |
| :---- | :---- |
| project\_id, project\_name | Stable project ID and full name; linked on screen. Both PDFs show the name; CSV retains the ID. |
| description | Optional existing description: full in project details, Detailed PDF and CSV; omitted from Summary. |
| owner\_name | Accountable owner's display name, shown throughout; distinct from risk responsibility or task assignment. |
| status, priority | Recorded manual lifecycle and priority. The five lifecycle labels are confirmed; priority labels remain proposed. |
| start\_date, target\_date | Optional project dates, date-only. Screen/PDF show missing-date labels; CSV uses blanks for absent dates. |
| update\_at, update\_author, update\_text | P: Select the latest non-withdrawn update by immutable progress\_published\_at under PUB-02. update\_at is that publication time; author and current corrected text accompany it. Full text on screen/Detailed/CSV; labelled extract in Summary. Editing time never changes selection or freshness. |
| todo\_count, in\_progress\_count, blocked\_count, done\_count, task\_total | Distinct eligible task counts; total is the four-state sum. Numbers/current-state bars do not represent project completion percentages. |
| risk\_count, issue\_count | Separate unresolved risk and issue counts; the Open/In Progress classification remains proposed. |
| attention\_eligible, past\_target, upcoming\_target, blocked\_tasks, no\_update, stale\_update | Five independent indicator booleans use section 21\. Only open, unarchived projects qualify; all five flags are false otherwise. |
| archived | Current archive flag, independent of lifecycle status. Identify included archived projects. |

## **Screen and PDF mapping**

P: Use sortable rows, cards, current-state bars and an attention list. Both PDFs include every matching project. Summary entries contain key fields, dates, counts, indicators, latest-update extract/date and every unresolved record's kind/title/responsible person/status. Detailed adds full latest-update text and those records' full descriptions/action notes. Allow page continuation; no top-items substitution.

## **Common CSV conventions**

P: Every CSV starts with generated\_at, reporting\_tz, filters\_json, repeated on data rows; filters\_json records applied filters and archive scope. Export all matching rows across pages. Use one header, no subtotal rows, UTC ISO timestamps, YYYY-MM-DD dates, true/false booleans, blank absent optional scalars and integer counts. Preserve Unicode/full text with quoting and formula protection. Filenames contain report name and UTC timestamp. Empty CSVs are header-only; the export dialog shows their applied scope. PDF choice never changes CSV content. Viewers receive permitted project/risk records and aggregates, never task IDs/details/assignees/discussion or team reports.

# **28 Project summary report fields**

P: Reuse section 27's ordered project CSV schema and common conventions: exactly one row when the selected project matches filters and permissions. Related unresolved records appear on screen/PDF without multiplying the project CSV row.

| Fields and CSV keys | Proposed definition and display rules |
| :---- | :---- |
| Project identity and purpose | project\_id, project\_name and optional description use existing values. Full description is available on screen and in Detailed/CSV; Summary omits it. |
| Accountable owner and lifecycle | owner\_name, status and priority appear in the header and both PDFs. Task counts cannot change manual project status. |
| Project dates | start\_date and target\_date appear together with missing-date labels. These are project dates, never task due dates. |
| Latest written update | P: update\_at, update\_author and update\_text use the latest non-withdrawn record by progress\_published\_at and its current corrected text (PUB-02). Correction metadata does not determine latest. No remaining publication gives an explicit absence label. |
| Task-state totals | todo\_count, in\_progress\_count, blocked\_count, done\_count and task\_total use eligible tasks. Viewers receive aggregates; task drill-through requires contributor/admin permissions. |
| Unresolved record totals | risk\_count and issue\_count stay separate, using the proposed unresolved classification from section 27\. |
| Unresolved records: screen/PDF only | Show every unresolved record's kind, title, responsible person and status. Summary is compact; Detailed includes full descriptions/action notes. No CSV child rows. |
| Attention and archive fields | attention\_eligible and five flags follow section 21; archived is the current archive flag. Archived projects never qualify; no combined rating. |

## **Screen and PDF mapping**

P: Order identity/dates, counts/indicators, latest update, then unresolved records. Both PDFs preserve that population. Summary uses a literal latest-update extract of up to 500 Unicode characters, shortened at a word boundary when necessary. Always label it as an extract; add an ellipsis only when text is omitted. Detailed/CSV contain full latest-update text; never silently truncate Detailed narratives. Earlier updates and task discussion are outside these outputs.

## **CSV, register and scope**

P: The project CSV contains full latest-update text and unresolved counts, without a nested register. Obtain individual records through the existing Risks and Issues CSV filtered to this project; initialise its status filter to unresolved when opened here. Users may select Closed in that separate register; embedded project lists remain unresolved. Combine the selected project with relevant standard filters. Explain a mismatch as an empty result instead of ignoring filters. Section 27's Viewer boundary applies to all formats.

# **29 Risks and issues report fields**

P: One CSV row per permitted matching risk/issue, using section 27's common prefix followed by table keys. Register filters may select Closed records, unlike the unresolved lists embedded in project summaries.

| Fields and CSV keys | Proposed definition and display rules |
| :---- | :---- |
| record\_id, kind, title | Stable record ID, Risk or Issue, and full title. Show kind/title throughout; infer no severity, score or critical classification. |
| project\_id, project\_name | Parent project identity: permitted link on screen and PDF grouping. Group headings are not additional records. |
| project\_owner\_name, project\_status, project\_priority, project\_target\_date | Current project context in CSV and filters. Label the date Project target; PDF group headings show project name/owner. |
| responsible\_name | Optional responsible person's display name; Unassigned on screen/PDF, blank in CSV. Never automatically substitute the project owner. |
| status | Record status, distinct from project\_status. Open/In Progress/Closed remain proposed labels. Show the recorded value throughout. |
| description | Optional description: full through screen expansion, Detailed PDF and CSV; omitted from Summary. |
| action\_notes | Full notes reachable on screen. Summary proposes a labelled extract up to 500 characters; Detailed/CSV contain full text. |
| created\_at, updated\_at | Current metadata, not history. Register shows last update; Detailed/CSV include both timestamps. Summary may show the update date. |
| project\_archived | Current parent-project archive flag. Apply archive scope and identify archived parents; record closure is independent. |

## **Filters and ownership**

P: Provide project selection, kind and record-status filters alongside project owner, lifecycle status, priority and target-date range. Label any additional responsible-person filter Risk/issue responsible person, separately from Project owner. Propose an unresolved default, with explicit All/Closed selection available. Selecting Closed must work in both PDF modes and CSV; it does not change project-summary lists.

## **Screen, PDF and access**

P: Sortable rows show project, kind, title, responsible person, record status and last update, with narrative expansion. Summary includes a concise entry for every matching record; Detailed contains those same records with full descriptions/action notes and page continuation. Do not repeat whole project updates per record. CSV always contains full narrative text. Summary extracts use saved wording, never generated paraphrases. Multiple grants never duplicate records. Viewers can read permitted project records under section 27's common boundary.

# **30 Team work report fields**

P: Apply AC-18 team entry before AC-04/AC-17 row filtering. Add needs\_active\_assignee to the proposed CSV after unassigned\_outstanding and label it separately on screen. It overlaps with Unassigned; do not sum the two conditions.

P: Contributors/admins only, with required task/project access; deny Portfolio viewers. One CSV row per distinct matching task regardless of assignees/board appearances. Use section 27's common prefix followed by table keys.

| Fields and CSV keys | Proposed definition and display rules |
| :---- | :---- |
| task\_id, title | Canonical ID and full title: linked on screen, with a concise entry for every matching task in both PDFs. |
| description | Optional description: available in task detail, full in Detailed/CSV, omitted from Summary. Neither mode includes discussion. |
| team\_id, team\_name | One responsible team per task. Show its context and group PDFs by team without duplicating tasks. |
| work\_origin, project\_id, project\_name | Project or Operational origin. Operational tasks have blank project columns; display Operational explicitly. |
| project\_owner\_name, project\_status, project\_priority, project\_target\_date | Current project context; blank for operational work. CSV includes it. Any displayed date is Project target, never a task deadline. |
| status | To Do, In Progress, Blocked or Done, shown throughout and used for current-state counts/bars. |
| assignee\_count, assignees\_json | Count unique stored assignees. CSV has one JSON array of {user\_id, name}, sorted by user\_id, or \[\]. Screen/PDF show all permitted names. Historical inactive references remain stored assignments. |
| unassigned\_outstanding | No stored assignee and state not Done. Keep inactive references as stored assignments; separately expose needs\_active\_assignee under ON-03 instead of hiding such work from remediation. |
| needs\_active\_assignee | P: True when state is not Done and no stored assignee is an enabled eligible Contributor/admin with current task access. Apply archive/filter scope. It may overlap with unassigned\_outstanding; never sum them as distinct tasks. |
| task\_archived, project\_archived | Current archive flags under parent/child rules. project\_archived is blank for operational tasks. Display the selected archive scope. |
| updated\_at | Current last-updated timestamp; neither completion date nor time spent in the present state. |

## **Screen, PDF and counts**

P: Show state counts, project/operational split, blocked/unassigned-outstanding lists and a sortable complete task table. Summary includes counts and every matching task, not only exceptions. Detailed adds full optional descriptions for the same population. Calculate totals from distinct task IDs before assignee expansion. Never repeat project narratives/totals per task. Counts measure records, not effort, utilisation or capacity. Viewer denial includes pages, counts and downloads.

## **Filter semantics**

P: Apply team, project, task-state and work-origin filters. An active project owner/lifecycle/priority/target-date filter excludes operational tasks because they lack a parent project; label this effect. Operational plus a project filter yields an explained empty result, without ignoring either filter. Across fields use AND; within a multi-select use OR. Exports include all matching tasks across screen pages.

# **31 Sources for identity and application design**

Business requirements come from the interview, subsequent choices and the 44-finding review. v1.11 preserves confirmed decisions and records new choices as Proposed. Publication correction, operational visibility and daily-work scope await explicit decisions. The accompanying build pack retains the v1.10 source mapping and all 53 legacy acceptance parents.

Official sources below support technical facts. Technology selections and service objectives come from the requirements decisions; unapproved resource, performance and product defaults remain proposals. Sources checked 13 November 2026\.

\[1\] Okta — Redirect vs. embedded authentication.

https\://developer.okta.com/docs/concepts/redirect-vs-embedded/

\[2\] Okta — Validate ID tokens.

https\://developer.okta.com/docs/guides/validate-id-tokens/main/

\[3\] Okta — OpenID Connect and OAuth 2.0 overview.

https\://developer.okta.com/docs/api/openapi/okta-oauth/guides/overview

\[4\] Okta Support — OpenID Connect application sessions and Okta sessions.

https\://support.okta.com/help/s/article/differences-between-openid-application-session-and-okta-sessions-and-how-to-end-them

\[5\] Django — Supported versions and release roadmap.

https\://www\.djangoproject.com/download/

\[6\] Django — Installation prerequisites and supported Python versions.

https\://docs.djangoproject.com/en/5.2/faq/install/

\[7\] Django — Customising authentication and object permissions.

https\://docs.djangoproject.com/en/5.2/topics/auth/customizing/

\[8\] HTMX — Documentation.

https\://htmx.org/docs/

\[9\] Tailwind CSS — CLI and static stylesheet generation.

https\://tailwindcss.com/docs/installation/tailwind-cli

\[10\] Tailwind CSS — Browser compatibility.

https\://tailwindcss.com/docs/compatibility

# **32 Sources for deployment and product standards**

\[11\] Docker — Compose in production.

https\://docs.docker.com/compose/how-tos/production/

\[12\] Django — Deployment using Gunicorn.

https\://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/gunicorn/

\[13\] Canonical — Ubuntu release cycle and support.

https\://ubuntu.com/about/release-cycle

\[14\] PostgreSQL — Versioning and support policy.

https\://www\.postgresql.org/support/versioning/

\[15\] PostgreSQL — SQL dump backups.

https\://www\.postgresql.org/docs/current/backup-dump.html

\[16\] Okta — Org and custom authorization servers.

https\://developer.okta.com/docs/concepts/auth-servers/

\[17\] Okta — OIDC application integration settings.

https\://help.okta.com/en-us/Content/Topics/Apps/Apps\_App\_Integration\_Wizard\_OIDC.htm

\[18\] W3C — Web Content Accessibility Guidelines 2.2.

https\://www\.w3.org/TR/WCAG22/

\[19\] W3C — Understanding dragging movements criterion 2.5.7.

https\://www\.w3.org/WAI/WCAG22/Understanding/dragging-movements.html

\[20\] PostgreSQL — Date and time types.

https\://www\.postgresql.org/docs/current/datatype-datetime.html

\[21\] Docker — Persistent volumes.

https\://docs.docker.com/engine/storage/volumes/

\[22\] PostgreSQL — Filesystem backup requirements.

https\://www\.postgresql.org/docs/current/backup-file.html

\[23\] Tailwind CSS — Responsive design.

https\://tailwindcss.com/docs/responsive-design

\[24\] GitHub Docs — Responsible use of Copilot agents and human review.

https\://docs.github.com/en/copilot/responsible-use/agents

# **33 Daily Kanban interaction contract**

P: KX-01–KX-09 are the proposed interaction baseline for the first usable workflow. They preserve the confirmed four states, one responsible team, multiple equal assignees and project-link exception. Approval is recorded through DEC-03 and DEC-04 before Increment 2\.

## **Board frame and cards**

**KX-01  P.** Desktop board order: page title and project/team context; Create task and Refresh actions; filter controls and applied-filter summary; four labelled columns in the order To Do, In Progress, Blocked, Done. Show the current authorised scope as ‘Work you can access’. Counts are computed before pagination. Show last successful refresh time; a failed refresh keeps an explicit stale/error indicator.

**KX-02  P.** Each card shows its stable task ID, title, responsible team, all assignees through a readable compact list, and project name or Operational origin where relevant. Never imply a task deadline or task priority from project fields. Open the task through its title; offer a labelled Move to control and a task actions menu. A missing assignee is shown as Unassigned. Multiple assignees do not create duplicate cards.

**KX-03  P.** Board filters: title/ID text and one assignment mode (Anyone, Me, Unassigned, or selected eligible people). A project board also filters by responsible team; a team board filters by project and Project/Operational origin. Combine different fields with AND and selected values within one field with OR. Show Clear filters. Restrict every option, count and result to the current actor's scope. A project filter excludes operational work and explains that result. Filters apply to all columns and loaded pages, without saved personal views.

**KX-04  P.** Load 50 cards per column initially, with Load more and the total matching count. Do not place a 5,000-task board in the browser at once. Order each column by current-state entry timestamp ascending, then task ID ascending. New tasks and cross-column moves append to the destination. Comments, title/description edits and assignee changes do not change position. Same-column drops do nothing; manual ranking and task priority remain unselected.

**KX-05  P.** Done initially shows tasks that entered their current Done state within the last 30 elapsed days, including the exact UTC cutoff. Label both the recent count and the complete authorised Done count under the other active filters. Show older Done removes only that display window. Older Done work remains searchable and reportable. Reopening a task changes its state normally. The display window never archives or deletes work.

## **Creation, detail and movement**

**KX-06  P.** Create task opens a clearly labelled form: title (required), description (optional), responsible team (required), project/origin, and optional multiple assignees. On a project board fix the project context; preselect a team only when exactly one eligible choice exists. Otherwise require an explicit team choice. On a team board preselect that team and require a Project or Operational choice; a project selection must be visible and writable for task creation. New tasks start To Do. Show owner/team/visibility implications before saving. Preserve entered text on validation errors and prevent duplicate submissions.

**KX-07  P.** Task detail has a stable direct URL and presents title/ID, status, project or Operational context, responsible team, assignees, description, discussion and activity in that order. A desktop side panel may show the same content; narrow screens use a full page. Return to board restores the applied filters and usable position. Use explicit Save/Cancel for detail edits. Show pending, saved, denied and conflict states without discarding unsaved text. Only display project-link controls to an actor who may perform that operation; the server enforces the same rule.

**KX-08  P.** Dragging and Move to invoke one narrow workflow operation. Send destination, expected workflow revision and expected scope revision, never stale description or assignment fields. On success refresh affected columns/counts and record one activity event. If a moved card falls outside the current filter/page, show a saved message and permitted task link. On failure restore the server state and announce the reason. Recheck current visibility, action authority, archive/lifecycle state and scope revision transactionally. An unrelated description edit may coexist; a competing move or changed scope requires reload.

**KX-09  P.** On phones use a labelled column selector with counts, plus an optional grouped list; do not squeeze four columns into the viewport. Keep Create, filters, task detail, comments and Move to available by simple tap and keyboard. Restore focus after dialogs and announce successful/failed moves. Distinguish a genuinely empty column, no filter matches, loading failure and denied access. Refresh after the actor's own save and on explicit Refresh; do not replace an open editor or move cards underneath an ongoing drag.

# **34 Finding and following work**

P: Search, My tasks and in-app notifications are proposed first-release scope. They need no separate search service, email integration or saved-view system. DEC-03 records approval; POL-01 controls their visibility.

**FND-01  P.** Provide global project/task search by case-insensitive exact/prefix stable ID and name/title text. Search no discussion, retained revisions or withdrawn text in this release. Portfolio viewers receive permitted projects only; contributors/admins also receive permitted tasks. Apply authorisation before matching, suggestions, snippets, totals and pagination. Default to unarchived records; an explicit archive switch includes permitted archived work. Use the existing PostgreSQL service, indexed queries, a 200-character query limit and stable ordering: exact ID first, then title/name and ID. Include search in the approved interactive performance workload.

**MY-01  P.** Provide a fixed My tasks page for contributors/admins, as their proposed landing page; Portfolio remains the viewer landing page. Select tasks where the current user is one of the stored assignees and still has task access. Default to unarchived To Do/In Progress/Blocked work whose parent is not archived. Offer state, team, project and work-origin filters and explicit Done/archive inclusion. Show each task once with a direct permitted link. This is a fixed product view, not saved personal filter management.

**NT-01  P.** Provide an in-app inbox and unread count. Notify each newly added eligible assignee of assignment, and current eligible assignees of another person's new comment or workflow-state change. Omit the actor. Assignment replacement notifies only newly added people. Editing an existing comment does not create another notification. No email, browser push, mentions, watchers or external messaging is included.

**NT-02  P.** Create notification records atomically with the business event and make the recipient/event pair unique. Store recipient, task/event identifiers, created time and read time; resolve visible labels from current authorised data rather than copying comment bodies. Recheck recipient state/role and task access for rows, links and unread counts. Revoked or withdrawn targets contribute no displayed content or unread count. An assignment never creates access.

**NT-03  P.** Support unread/all filters, opening the permitted task, individual Mark read and Mark all currently accessible notifications read. Page by newest first. Refresh on opening and, while the inbox indicator is visible, at most every 60 seconds; pause polling when the page is hidden. Polls do not extend idle sessions. Proposed notification retention is 90 days; deleting notifications does not delete task activity. Store no delivery promise while a user is signed out.

## **Maintenance actions and onboarding**

**BK-01  P.** Allow selected-task bulk assignee replacement, responsible-team change and archive, with a proposed limit of 100 explicit selected IDs. Bulk archive is limited to Done tasks initially. Show action, selected count and resulting team/assignees before confirmation. Select all means only the explicitly selected set, never an undisclosed entire filtered population. Bulk project-link changes and bulk workflow-state moves are outside this minimal set.

**BK-02  P.** Recheck current visibility, per-action permission, destination eligibility, lifecycle and revision for every selected task within one atomic transaction. One stale, denied or invalid item prevents the whole batch; show non-disclosing errors. Commit one activity event per changed task. Never use bulk editing to bypass project-link authority. A team-retirement checklist uses this operation to transfer outstanding work; remaining Done/history references stay readable under the agreed visibility policy.

**ON-01  P.** Keep confirmed Viewer-first admission. Explain the current role on first sign-in and identify the configured internal support contact. Administrators may select already-admitted, verified profiles for local Contributor promotion and team membership setup, with a preview and audit. Do not pre-match identities by email or infer elevated roles from an Okta assignment. Exact contact details remain a deployment input.

**ACT-01  P.** Add task activity for creation, workflow, responsible-team/project link, assignees and archive/restore changes. Record actor, server time, action and safe before/after identifiers; write it atomically with the task change. Record title/description edits as edit events without exposing old text through ordinary activity. Current task readers may see authorised activity; restrict full audit to administrators. Resolve old project/team labels against current access and redact inaccessible references. Record history does not introduce historical reporting or flow metrics.

**ON-02  P.** For planned leavers, transfer project ownership and review task/risk responsibility before departure. For urgent departures, suspend first; outstanding ownership must never delay revocation. Provide an administrator queue for projects owned by suspended or role-ineligible people, and a task filter for outstanding work with no active eligible assignee. Preserve historical references. Eligibility means an unsuspended Contributor/admin who can currently read the task, with team membership where required for operational work.

**ON-03  P.** Keep unassigned\_outstanding as no stored assignments and state not Done. Add needs\_active\_assignee as state not Done and no stored assignee currently eligible, applying the selected archive scope. These conditions may overlap and must not be summed as distinct work. Surface the second condition in authorised task views and the team report/CSV. Report actor-specific totals only; never show hidden-record counts.

# **35 Publication, lifecycle and ownership decisions**

P: The policies below require explicit product decisions. They do not silently amend confirmed ownership or role permissions. Section 4 is the canonical permission source; this section defines the proposed content and state behaviour.

**PUB-01  P.** The project owner or administrator may correct or withdraw a published progress update or risk/issue, with a required correction/withdrawal reason. Keep immutable original and revised bodies, actor/time and reason in an administrator-only audit. Ordinary readers see the current corrected text with an edited marker, or no withdrawn item. Direct record reads, search, counts, dashboards, report datasets and future export downloads must exclude withdrawn content. An administrator may restore a withdrawn item after review; restoration is audited and does not manufacture a new progress date.

**PUB-02  P.** Separate immutable progress\_published\_at from edited\_at. Correcting wording preserves progress\_published\_at and does not reset the 14-day freshness calculation. Publishing a genuinely new update creates a new record and new publication time. After withdrawal, the latest remaining published record supplies the update; if none remains, show No written update rather than Stale. Existing report update\_at means this progress publication time. Do not permit ordinary backdating in the first release.

**PUB-03  P.** Exclude withdrawn risks/issues from ordinary unresolved counts and register results. Invalidate pending or temporary exports when published content is corrected, withdrawn or restored. Retained audit text is not exposed through project readers, task history or ordinary exports. Already downloaded files and information already shown to a user cannot be recalled; subsequent server requests must use current policy and content.

**PUB-04  P.** When a project has blocked work, prompt its owner to explain the project-level consequence and next action in the written progress update. Link the viewer's blocked-project indicator to that permitted summary/update. Do not automatically copy task IDs, titles or discussion into viewer-visible text. A separate mandatory blocker-summary field is not added.

## **Work-state rules**

**LIF-01  P.** For an unarchived task in an unarchived Planned, Active or On Hold project, ordinary permitted task work is enabled. Completed or Cancelled projects prohibit new tasks, content/assignee/team/status edits, new comments and project-link moves into or out of them until the owner/admin reopens the project into one of the first three states. Project fields and corrections remain owner/admin actions. Reopening never changes task status automatically.

**LIF-02  P.** Archived projects/tasks are read-only for ordinary business edits. Explicit exceptions: existing authorised archive/restore operations; owner/admin access/ownership management; and PUB-01 correction/withdrawal/restoration of published project text. Restoring a task within an archived parent clears only its task archive flag and leaves it absent from ordinary boards. Restoring a project leaves lifecycle and individually archived tasks unchanged. Archive/restore is housekeeping, not completion.

## **Optional changes to confirmed authority**

**OPT-01  P.** GI-03 option: allow a risk/issue's named responsible person to edit only its action notes and record status while they are a Contributor/admin with project access. Other fields, assignment and withdrawal remain owner/admin-only. Until this amendment is approved, the confirmed owner/admin-only rule and AT-02 continue unchanged.

**OPT-02  P.** GI-07 option: let administrators select an eligible initial owner during project creation; contributors still become owner of their own new projects. Record creator and owner separately. Until approved, the confirmed creator-as-initial-owner rule and AT-01 continue unchanged. This optional convenience need not block the first usable workflow.

# **36 Engineering contracts for safe implementation**

P: These are reviewable implementation contracts, not claims about an existing application. A technical lead must approve the relevant decisions and evidence gates. Confirmed access and reporting outcomes remain binding. Sources \[25\]–\[33\] support component facts; architecture and numeric defaults remain proposals.

**ID-01  P.** Find or create a profile exclusively by the exact validated (issuer, subject) pair, protected by a database uniqueness constraint and transaction-safe creation. Email/display name/username are mutable attributes, never lookup, fallback, linking or recovery keys. Different subjects with the same reused email remain different people with no transferred roles/history. Review lookup, create and update hooks of the chosen OIDC library. If using mozilla-django-oidc, override its email-based lookup and creation behaviour; changing the username algorithm alone is insufficient. Validate UserInfo subject against the ID-token subject. \[25, 26\]

**POL-01  P.** One explicit-actor application policy module implements section 4\. Protected selectors return only authorised records and fields. Every view, HTMX fragment, list, count, search, autocomplete, board, My tasks, notification, report and worker uses those selectors before aggregation, pagination or serialization. Missing actor or unsupported action denies access. Do not rely on browser controls or thread-local identity. Entry points must not query protected models without the policy boundary; document and review narrow migration/operator exceptions.

**POL-02  P.** Mutations retrieve authorised current state, check the specific action and commit atomically. Visibility does not imply project-field, project-link or lifecycle authority. Recheck scope under concurrency. Disable generic admin views that bypass the service's intended boundary, or subject them to the explicit administrator policy. Test negative direct requests across every protected surface, including nested labels, filter choices, output metadata and counts. Architecture review must check for unscoped ORM use.

**POL-03  P.** Start with direct indexed PostgreSQL report queries and a consistent current-data read; do not implement an application report-result cache initially. Load-test before claiming the target is met. Add caching only after a measured need and a reviewed permission/withdrawal invalidation design. Reader-dependent team totals are intentional and labelled Work you can access; no count of inaccessible records is exposed.

**CON-01  P.** Keep optimistic revisions for detail replacement. Give task moves a monotonic workflow revision, plus a scope revision changed by project/team/archive changes. A narrow move compares these revisions and current project lifecycle/permission before saving only workflow fields. Unrelated description edits can coexist. Competing moves, a move away and back, or changed scope reject a stale board action without lost updates. Save the activity event in the same transaction.

## **Background exports and temporary outputs**

**JOB-01  P.** Generate PDFs asynchronously. The web request validates filters/scope, creates a durable PostgreSQL job and returns job status promptly. A separate Compose worker uses the same versioned Django image; start with one render at a time. PostgreSQL stores actor, report/mode/filters, state, attempts, lease/expiry and safe error information. Use short lease transactions and recover expired leases after crashes; rendering never holds a database lock or transaction open. Duplicate attempts must not publish obsolete or duplicate results. No additional broker is proposed. \[27, 28\]

**JOB-02  P.** Propose at most one queued/running export per user and 20 queued jobs overall. Explicitly configure render wall-time, memory/CPU, input/page/output-size and temporary-disk limits after a representative benchmark. Before the reporting build, approve numeric limits and maximum supported scopes for every report/mode; before reporting release, prove full-volume, crash/restart and saturation behaviour. Export all matching authorised records or return a clear limit/failure response. Never label a truncated result complete. Queue/status polling does not renew session activity. Approve a bounded maximum attempt count and retry backoff. Validation, permission and disclosure-revision failures are terminal; retryable infrastructure failures stop at the attempt budget and become a visible failed job. A repeatedly crashing render cannot monopolise the worker indefinitely.

**JOB-03  P.** Use the same job path for CSV initially. Take a short consistent authorised data snapshot with its disclosure revision, then render outside the transaction. Retain completed files privately for 60 minutes from publication; serve them only through authenticated downloads by the requesting user only, subject to current authorisation. No public/static file URLs, permanent report history or ordinary backup of generated files. Remove expired/failed files and monitor cleanup/disk failures. Retain only safe job metadata under the approved audit policy.

**JOB-04  P.** For this deployment, propose one organisation-wide disclosure revision. Increment it in the same transaction as changes to grants, project ownership, membership, roles, suspension, visibility, task scope or published-text correction/withdrawal/restoration. Capture the revision with report data. Recheck requesting actor state, role, current scope and revision before publication and on each download; refuse obsolete results and invite regeneration. This deliberately invalidates more files than necessary. Maintain and test a complete mutation list, including bulk/admin paths. An already-started authorised response or downloaded copy cannot be recalled.

**JOB-05  P.** Select a maintained, pinned and security-patched WeasyPrint release. Render trusted application templates with all user text escaped; no user HTML/CSS/SVG or file attachments. Permit only fixed packaged fonts/images/styles through the selected release's supported fetcher API. Deny all other network/filesystem URLs, redirects, path traversal and symlink escape; never fall back to a general fetcher. Limit the render subprocess's privileges, filesystem, runtime and memory. A container alone is not a network-fetch prohibition. Test malicious references and long text. \[29, 30\]

## **Sessions, browser policy and local identity**

**SES-01  P.** Implement separate server-side authenticated\_at and last\_user\_activity\_at clocks. Working defaults remain 30 minutes idle and eight hours absolute. Reject a protected request at either deadline or after local suspension. Only server-classified user navigation, explicit filter/search actions and successful interactive form actions refresh inactivity. Background refresh, notifications, export-status polling and heartbeats do not. Use server time, prevent concurrent responses moving activity backwards, and never reset the absolute clock during token/background refresh. \[31\]

**CSP-01  P.** Enforce a tested Content Security Policy with same-origin packaged scripts/styles/assets; deny objects, framing and inline/eval scripts. Use HTMX allowEval=false, allowScriptTags=false, selfRequestsOnly=true, historyCacheSize=0 and includeIndicatorStyles=false. Package event handlers and indicator CSS externally. Do not use hx-on, evaluated trigger filters, js-prefixed hx-vals/hx-headers or runtime CDN scripts. Verify the actual Okta redirect, drag library and every interactive screen with policy enforcement; do not weaken it just to silence component failures. \[8\]

**LOCAL-01  P.** Use a pinned Dex container as a development-only OIDC provider in an explicit Compose profile, with synthetic local users and stable issuer/subject identities. Exercise the same authorization-code flow, signed-token validation and profile mapping as production; no sign-in bypass. Document a single exact issuer hostname reachable by browser and containers. Seed roles against synthetic identity pairs, never production email. Production startup rejects development identity mode, known development issuers/secrets and unapproved issuer/callback configuration; the production profile excludes Dex. \[32\]

**LOCAL-02  P.** A newcomer must be able to start app, database and local identity from a clean checkout and sign in as each synthetic role without organisational secrets. Demonstrate this before Increment 2\. Dex does not prove Okta assignments, MFA or organisational session behaviour: a separate real Okta test registration and staging verification are required before production release.

**OPS-01  P.** Treat monthly availability and recovery time as separate measures. The confirmed four-supported-hour RTO remains. Proposed 99.5% monthly availability needs explicit service-owner acceptance of the single-VM tradeoff. At an illustrative 168 support hours it permits 50.4 minutes outage; four in-window hours yield approximately 97.62%. Use actual calendar minutes, record misses and agree maintenance treatment. Do not claim that meeting RTO guarantees the availability target.

**OPS-02  P.** Name the local-suspension/Okta-unassignment operator and agree a revocation window. Suspend immediately for urgent departures, then remediate ownership. If the manual workflow cannot meet the approved window, select and test automation before launch. Removing only the Okta assignment is not a claim of immediate local-session revocation. The next protected request after local suspension must fail.

# **37 Increment gates, decisions and deployment inputs**

GATE-I2  C. All ten High findings must be settled before Increment 2\. The new proposals below have no recorded approval yet; application checks are planned and have not been run.

GATE-I2.P  P. Passing requires an approved option or explicit approved deferral for each High finding; an adopted Increment 2 default set; and recorded foundation evidence for issuer/subject identity, direct-request non-disclosure and a second developer’s clean-checkout sign-in. A deferral needs an owner, reason, impact and replacement gate; it is not automatic acceptance.

P: Approve export topology, limit strategy and failure boundaries with representative feasibility evidence before Increment 2\. Approve numeric resource budgets before Increment 6 and prove full capacity/recovery before its release. Later production inputs may remain Open with owners and due gates. A recommendation copied into this document does not close a finding.

| High finding | Required disposition / evidence |
| :---- | :---- |
| GI-01 | Service product owner. Selected operational-task and team-board visibility matrix, including assignment/transfer implications. |
| GI-02 | Service product owner and information owner. Selected correction/withdrawal policy, audit audience and freshness semantics; read/export suppression cases defined. |
| SU-01 | Service product owner. Approved title/ID search scope, eligible record types and actor-scoped results/counts; implementation increment assigned. |
| SU-02 | Service product owner. Approved fixed My tasks scope/defaults and access behaviour; it is not a saved personal view. |
| SU-03 | Service product owner. Approved notification channel, event/recipient rules, visibility rules and implementation increment. |
| TS-01 | Development technical lead with identity owner. Identity design forbids email matching; foundation tests cover issuer/subject identity, email change/reuse and concurrent admission. |
| TS-02 | Development technical lead. Approved execution topology, limit strategy and failure contract, with representative feasibility evidence. Approve numeric resource limits before Increment 6; full report templates and capacity/recovery checks follow in that increment. |
| TS-03 | Development technical lead. Canonical policy module/selector contract, entry-point inventory and passing foundation deny/non-disclosure cases. |
| DR-01 | Service product owner and development technical lead. Accepted Increment 2 default register, with IDs, authority, rationale and decision dates. |
| DR-02 | Development technical lead. Clean-checkout local sign-in demonstration and production refusal of development identity configuration; real-Okta release test planned. |

## **Decision register**

P: Each DEC entry is awaiting decision. The build pack records affected IDs, recommendation, authority, due gate, approval person/date, selected option and rationale as separate fields. Empty approval fields are intentional; no approval has been inferred.

| Decision / owner | Recommended choice and due gate |
| :---- | :---- |
| DEC-01 · Operational visibility and team entryService product owner | Adopt AC-17/AC-18: team-member Contributors and administrators only; project grants still filter project work; new operational assignees and target teams require eligibility. Due: Before Increment 2\. |
| DEC-02 · Published-content correction and withdrawalService product owner and information owner | Adopt PUB-01–PUB-03: owner/admin correction/withdrawal and administrator-only restoration, administrator-only revisions, unchanged progress timestamp on correction, export invalidation. Due: Before Increment 2 policy; implement before publication to viewers. |
| DEC-03 · Everyday finding and following workService product owner | Adopt title/ID search, fixed My tasks, in-app assignment/comment/status notifications and the KX interaction baseline. Use no email/push or saved views. Due: Before Increment 2\. |
| DEC-04 · Creation, assignment and lifecycle defaultsService product owner with technical lead | Require nonblank project/task name/title; project status Planned, priority Low/Medium/High default Medium, task status To Do; project dates optional with target not before start; zero or more eligible assignees; explicit/contextual team selection; all four-state transitions; stable entry-time order; 30-day Done display; LIF-01/LIF-02 write locks and explicit exceptions. Preserve confirmed creator-owner rule. Due: Before Increment 2\. |
| DEC-05 · Concurrency, task history and bulk actionsProduct owner and technical lead | Adopt CON-01 move/workflow/scope revisions and ACT-01 activity. Adopt BK-01/BK-02 selected batches of at most 100 for assignee replacement, responsible team and Done archive; no bulk project links. Due: Concurrency/history contract before Increment 2; bulk details before Increment 3\. |
| DEC-06 · Identity and local developmentTechnical lead with identity owner | Approve ID-01 issuer/subject-only identity and selected OIDC adapter; LOCAL-01/02 dev-only Dex; no email fallback or production bypass. Demonstrate local login and identity regressions before Increment 2\. Due: Before Increment 2\. |
| DEC-07 · Single policy boundary and CSPTechnical lead | Approve POL-01–03 and CSP-01: explicit actor-scoped selectors/action checks, negative cross-surface cases, no initial report-result cache and eval-free enforced browser policy. Due: Policy contract and foundation evidence before Increment 2\. |
| DEC-08 · Asynchronous exportsTechnical lead with information owner | Approve same-image Compose worker with durable PostgreSQL jobs, one render, one pending job per user, 20 queued maximum, private 60-minute files and disclosure revalidation. Approve renderer/resources from benchmark before reporting build and verify recovery before release. Approve bounded retries/backoff and terminal failures. Due: Topology/failure contract before Increment 2; numeric resource limits before Increment 6\. |
| DEC-09 · Session and offboarding policyService owner with identity owner | Approve proposed 30-minute idle/eight-hour absolute middleware and coordinated local suspension plus Okta unassignment; set a named operator and revocation window. Use automation if manual timing cannot meet that window. Due: Policy before session build; process and staging evidence before pilot. |
| DEC-10 · Reporting and publication field defaultsService product owner | Adopt exact field mappings, proposed risk fields/statuses, optional responsibility, filter/archive semantics, Europe/London reporting dates, elapsed update age and 500-character Summary extract after review. Due: Risk/update defaults before Increment 4; reporting defaults before Increment 5\. |
| DEC-11 · Operations, versions and acceptance conditionsService owner and development operational lead | Select supported version pins/host, approve performance/browser/accessibility/retention proposals and the availability tradeoff. Preserve 24-elapsed-hour RPO and four-supported-hour RTO. Due: Relevant component before use; production inputs before pilot. |
| DEC-12 · Delegated risk updates — optionalService product owner | Optionally adopt OPT-01 for eligible responsible Contributors to edit action notes/status only. Otherwise retain owner/admin-only management. Due: Before Increment 4 if selected. |
| DEC-13 · Administrator-selected initial owner — optionalService product owner | Optionally adopt OPT-02; otherwise retain create-then-transfer. Due: Before implementing optional creation shortcut. |
| DEC-14 · Delivery and handover baselineService product owner and development lead | Adopt the seven-increment plan, atomic acceptance catalogue, small/scale fixture profiles and generated repository handoff. Record actual approver, decision date, chosen option and evidence per decision. Due: Before Increment 2 planning baseline. |

## **Deployment responsibilities**

O: Actual accountable people and calendar dates must be supplied. The roles and relative due gates below are P; they do not invent organisational assignments, hostnames or credentials. Keep secret values outside the register.

| Input and accountable role | Due gate / required evidence |
| :---- | :---- |
| Host distribution/version, VM resources and persistent volumesDevelopment operational lead | Before staging deployment. Approved host specification and available capacity/storage paths |
| Container registry and image promotion/rollback accessDevelopment technical lead | Before first staging build promotion. Repository, image-pinning, operator access and rollback procedure |
| Operator accounts, secrets location and initial administrator bootstrapDevelopment operational lead | Before staging sign-in; reverified before production. Access ownership and controlled bootstrap procedure; no secret values in the register |
| Internal DNS name, ingress/VPN rules and HTTPS certificate lifecycleDevelopment operational lead | Before staging integration and before pilot. Approved FQDN, routes, network restrictions and renewal ownership |
| Okta issuer, Web Application, callback/logout URLs and assignmentsOrganisational identity owner | Before real-Okta staging acceptance. Validated non-secret configuration references and assigned test identities |
| Session policy and offboarding/revocation windowService owner with identity owner | Policy before relevant middleware build; real process before pilot. Selected idle/absolute/revocation rules and accountable process owner |
| Backup target, recoverable point monitoring and restore accessDevelopment operational lead | Before pilot. Off-host recovery point and executed restore result against confirmed RPO/RTO |
| Observed holiday/Christmas closure dates and incident-clock rulesService owner | Before support-calendar monitoring is accepted. Annual calendar source, timezone and incident-clock agreement |
| Business/audit/export/log retention and withdrawal handlingInformation owner | GI-02 policy before Increment 2; production retention before pilot. Approved data-class retention/disclosure rules |
| Availability exclusions, browser/accessibility scope and performance test conditionsService owner | Before release acceptance testing. Selected targets and the actual measurement method |

## **Fixtures and acceptance handover**

FIX-01  P. Provide a small deterministic profile for ordinary local/CI work: 12 accounts, four teams, 12 projects, 80 tasks, 160 comments, 16 risks/issues and 16 updates. Cover all roles, grants, lifecycle/workflow/archive states, zero/multiple/inactive-only assignees and boundary dates. Use synthetic identities, a fixed seed and an injected reference clock.

FIX-02  P. Provide a separate scale profile: 350 accounts, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a largest board of 5,000 tasks, tested with 30 mixed active users. Proposed distribution: 40,000 project tasks, 10,000 operational tasks, 1,000 risks/issues and 1,000 updates. Include long text, denied/restricted paths and export/revocation cases. These are workload assumptions, not business limits.

FIX-03  P. Version the generator/schema and refuse production fixture loading. Compute expected actor-specific counts independently of production selectors. Use the scale fixture for performance/export/recovery gates, not every low-impact edit. No real people, credentials or external messages are required.

TEST-01  P. Retain AT-01–AT-53 as parent aliases; the build pack splits them into independently verifiable child cases with basis, setup, action, one expected outcome, source requirements and execution state. New cases reference KX/FND/MY/NT/PUB/POL/JOB/LOCAL contracts. Every application case is Not run. A test plan is not implementation evidence.

DOC-01  P. The accompanying repository pack contains section Markdown, canonical policy/decision/findings JSON, atomic acceptance and delivery/deployment/fixture contracts. This revision generates review and build views together. Adopt one versioned source at handover and regenerate derivatives; never maintain three independent permission definitions. Preserve C/P/O markers in AI coding prompts and cite requirement/decision IDs for each change.

# **38 Review disposition and revision history**

All 44 supplied findings are tracked below. Only the ten explicitly rated High are labelled High; the review did not supply ratings for the remaining findings. “Corrected” means document wording or traceability corrected, not a tested application fix. Proposed amendments remain unapproved.

## **Gaps and inconsistencies**

| Finding / disposition | Change or retained boundary |
| :---- | :---- |
| GI-01 · HighDecision required | Team-only operational access and team entry proposed; assignment/transfer rules explicit. References: AC-17/18; DEC-01. |
| GI-02 · HighDecision required | Risk editing already exists; add controlled withdrawal/correction and protected revisions. References: PUB-01/03; DEC-02. |
| GI-03Optional amendment | Owner/admin-only management is confirmed; limited responsible-person editing needs approval. References: OPT-01; DEC-12. |
| GI-04Decision required | Define closed/archived task write locks and explicit restore/correction exceptions. References: LIF-01/02; DEC-04. |
| GI-05Proposed remediation | Suspend first; expose orphaned ownership and no-active-assignee work separately. References: ON-02/03; OPS-02. |
| GI-06New scope proposed | Atomic task activity, safe historical labels and administrator audit; no analytics expansion. References: ACT-01; DEC-05. |
| GI-07Optional amendment | Creator-owner is confirmed; admin-selected initial owner remains optional. References: OPT-02; DEC-13. |
| GI-08Decision required | Corrections retain publication time; withdrawal falls back to remaining published update. References: PUB-02; DEC-02. |
| GI-09Scope clarified | Reader-specific totals are correct. Label scope without revealing hidden counts. References: D-03.P; POL-03. |
| GI-10Editorial correction | Explicit metric/performance bases; mixed clauses separated in build assertions. References: M-06/08; §16; catalogue. |
| GI-11Editorial correction | Add truthful v1.10/v1.11 revision and decision ledger; no invented approvals. References: §38; decisions.json. |
| GI-12Editorial correction | Use responsible team, distinct from person assignments. References: KB-02; glossary. |

## **Scope and usability**

| Finding / disposition | Change or retained boundary |
| :---- | :---- |
| SU-01 · HighNew scope proposed | Permission-scoped title/ID project/task search using PostgreSQL. References: FND-01; DEC-03. |
| SU-02 · HighNew scope proposed | Fixed My tasks across allowed work; no saved personal views. References: MY-01; DEC-03. |
| SU-03 · HighNew scope proposed | In-app assignment/comment/state notifications; current-scope unread counts. References: NT-01/03; DEC-03. |
| SU-04New scope proposed | Assignment/project/origin/team/text board filters with scoped options/totals. References: KX-03; DEC-03. |
| SU-05Default replacement | Stable state-entry order; comments do not reorder; no implicit task priority/rank. References: KX-04; DEC-04. |
| SU-06Default proposed | Recent Done display with older access; reversible selected Done archive. References: KX-05; BK-01. |
| SU-07Confirmed policy retained | Viewer-first remains; explain onboarding and offer audited local promotion. References: AC-01; ON-01. |
| SU-08Planning correction | All three dashboards, four reports, two PDF modes and CSV map to increments. References: §12; DEC-14. |
| SU-09New scope proposed | Bounded selected-task team/assignee/archive batches, atomic validation. References: BK-01/02; DEC-05. |
| SU-10Boundary retained | Owner writes project-level blocker context; no automatic task-detail disclosure. References: PUB-04; AC-02. |

## **Technical and security**

| Finding / disposition | Change or retained boundary |
| :---- | :---- |
| TS-01 · HighEngineering gate | Explicit validated issuer/subject only; library lookup/create paths and unique constraint. References: ID-01; DEC-06. |
| TS-02 · HighEngineering gate | Same-image worker, durable queue, budgets, crash recovery and private temporary outputs. References: JOB-01/04; DEC-08. |
| TS-03 · HighEngineering gate | One explicit-actor policy boundary before counts/pagination; prohibit bypass. References: POL-01/02; DEC-07. |
| TS-04Engineering proposal | Patched renderer, trusted escaped templates, denied arbitrary fetching and resource limits. References: JOB-05; DEC-08. |
| TS-05Default replacement | Narrow workflow/scope revisions allow unrelated detail edits to coexist. References: CON-01; DEC-05. |
| TS-06Implementation specified | Two server clocks; background requests never renew idle activity. References: SES-01; DEC-09. |
| TS-07Storage clarified | Temporary 60-minute private handoff proposed; no permanent export-history feature. References: JOB-03/04; DEC-08. |
| TS-08Tradeoff clarified | RTO and availability are separate. Preserve confirmed recovery; decide SLO tradeoff. References: OPS-01; DEC-11. |
| TS-09Operational decision | Name operator and revocation window; local suspension remains necessary. References: OPS-02; DEC-09. |
| TS-10Simplification proposed | No initial report-result cache; benchmark before claiming performance. References: POL-03; RP-07. |
| TS-11Source refreshed | 26.04 proposed for new fallback hosts; supported organisational standard takes priority. References: §14; source 34\. |
| TS-12Policy refreshed | Track actual support dates and annual policy; no automatic unreleased upgrade. References: §13; source 33\. |
| TS-13Engineering proposal | Enforced CSP and eval-free HTMX conventions before UI implementation. References: CSP-01; DEC-07. |

## **Developer readiness**

| Finding / disposition | Change or retained boundary |
| :---- | :---- |
| DR-01 · HighDecision gate added | Adopt Increment 2 prerequisites explicitly; P is not approval. References: GATE-I2; DEC register. |
| DR-02 · HighEngineering gate | Dev-only genuine OIDC and clean-checkout proof; production rejects development mode. References: LOCAL-01/02; DEC-06. |
| DR-03Consolidated | Canonical permission catalogue; other prose references it. References: AC-01/22; POL-01. |
| DR-04Interaction proposed | Board, create form, task detail, narrow screens, paging and conflicts specified. References: KX-01/09; §33. |
| DR-05Terminology clarified | Separate Active lifecycle, unarchived records, enabled profiles and active load. References: §39; glossary. |
| DR-06Catalogue supplied | Split legacy parents into atomic cases; preserve basis and Not run evidence. References: TEST-01; build pack. |
| DR-07Build pack supplied | Versioned Markdown/JSON by area with source map and canonical policy. References: DOC-01; build pack. |
| DR-08Ownership register added | Accountable roles and due gates; actual names/dates still Open. References: §37; deployment-inputs.json. |
| DR-09Fixtures specified | Small CI and separate full-volume fixtures with deterministic boundaries. References: FIX-01/03; fixtures.json. |

## **Verified revision ledger**

| Version / date | Change and approval state |
| :---- | :---- |
| 1.10 · 13 Nov 2026 | Verified baseline: confirmed lifecycle labels, five attention indicators and dashboard presentation; detailed layouts/fields/defaults retained their stated basis. Source SHA-256: 5cef36bda419bba31420c2e500c917e0b7b1e05c82e3afdfd0273690570cacbe. |
| 1.11 · 13 Nov 2026 | 44-finding remediation: canonical permissions; Kanban and personal-work proposals; publication/lifecycle proposals; identity/worker/policy/CSP contracts; updated support guidance; decision/deployment registers, fixtures and atomic build handover. Existing C decisions preserved. New P/O choices and implementation evidence remain pending. |

P: Future approval entries record the affected requirement and decision IDs, selected option, actual approver, date, rationale and superseded rule. No earlier decision dates or approvals have been reconstructed.

# **39 Glossary and additional primary sources**

| Term / basis | Meaning |
| :---- | :---- |
| Active projectC | A project whose manual lifecycle status equals Active; one of five confirmed labels. |
| Open projectC | A project whose lifecycle is Planned, Active or On Hold. Archive state is a separate condition. |
| Unarchived recordP for archive mechanics; terminology clarification | A project/task whose own archive flag is clear. Do not use Active as a synonym. |
| Current board scopeP | The selected board/filter population under approved archive and visibility rules; not a lifecycle status. |
| Enabled profileP terminology for existing lifecycle proposal | A local user profile that is not suspended; separate from role, Okta assignment and session validity. |
| Active concurrent userP measurement definition | A user generating representative application activity during a workload measurement, not merely an idle signed-in session. |
| Responsible teamC | The single team accountable for a task. It is distinct from the people assigned to the task. |
| AssigneeC | A person assigned to a task; multiple assignees have equal responsibility. Assignment does not grant visibility or a Contributor role. |
| Accountable project ownerC | The project's owner relationship, carrying the agreed owner-only actions; not an application-wide role. |
| Risk or issue responsible personP field/permission proposal | The optional person recorded against a risk/issue; any extra edit authority requires the GI-03 decision. |
| Outstanding taskP calculation definition | A task in To Do, In Progress or Blocked, under the report's eligible archive/filter scope. |
| Unresolved risk or issueP | A record in the proposed Open/In Progress risk-status set; do not confuse Open with project lifecycle grouping. |
| Current-position reportC | A report over current retained records at generation time, without reconstructing past portfolio/team states. Audit history is a separate purpose. |
| Finding dispositionP process definition | The state of review remediation; it does not replace the C/P/O basis of the requirement or constitute user approval. |

## **Additional sources checked 13 November 2026**

These sources support technical component facts. Selection of a component or architecture remains Proposed unless a separate decision approves it. Existing sources \[1\]–\[24\] remain in sections 31–32.

\[25\] OpenID Connect Core — stable subject and issuer identity; UserInfo validation.

https\://openid.net/specs/openid-connect-core-1\_0.html

\[26\] mozilla-django-oidc — user lookup and creation defaults.

https\://mozilla-django-oidc.readthedocs.io/en/stable/installation.html

\[27\] Gunicorn — worker timeout semantics.

https\://gunicorn.org/reference/settings/

\[28\] PostgreSQL 18 — SELECT and SKIP LOCKED queue use.

https\://www\.postgresql.org/docs/18/sql-select.html

\[29\] WeasyPrint — rendering security and resource risks.

https\://doc.courtbouillon.org/weasyprint/stable/first\_steps.html\#security

\[30\] CourtBouillon — WeasyPrint v68 fetcher security change.

https\://www\.courtbouillon.org/blog/00061-weasyprint-68/

\[31\] Django 5.2 — session expiry behaviour.

https\://docs.djangoproject.com/en/5.2/topics/http/sessions/

\[32\] Dex — built-in local connector.

https\://dexidp.io/docs/connectors/local/

\[33\] Django — annual release cycle announced 10 August 2026\.

https\://www\.djangoproject.com/weblog/2026/aug/10/annual-release-cycle/

\[34\] Canonical — Ubuntu 26.04 LTS release notes.

https\://documentation.ubuntu.com/release-notes/26.04/