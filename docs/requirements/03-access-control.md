# Access Control Requirements

| | |
|---|---|
| **Document** | 03-access-control.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.5 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-62, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service product owner + security |

## 1 Purpose of this document

This document is the canonical permission source for the service. It contains:

- the permission catalogue AC-01–AC-29 (section 2), with notes on these topics (revised 2026-12-02, R-009, R-014, R-036):
  - the manual RAG rating and manual card order (section 2.6)
  - administrator bootstrap and recovery (section 2.7)
  - write authority under concurrency (section 2.8)
  - client purge (section 2.9)
- the visibility rules VS-01, VS-02, D-02 and D-03 (section 3)
- the audience and role decisions (section 4)
- the access and identity acceptance tests (section 5).

Other documents describe workflows and refer to the AC IDs here. They must not define separate permission conditions.

The legend in 00-overview defines the status markers C (Confirmed), P (Proposed) and O (Open). Decisions DEC-01–DEC-62 are recorded in 07-decision-register. (revised 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) (revised 2026-12-04, DEC-32) (revised 2026-12-04, DEC-33) (revised 2026-12-29, DEC-62) Open items OI-01–OI-08 are also recorded there. OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08 are closed by DEC-20–DEC-26. (revised 2026-12-02, DEC-20–DEC-26) DEC-31.3 closes OI-04. DEC-31.4 closes OI-05. (revised 2026-12-04, DEC-31) Superseded by DEC-32: "Decisions DEC-01–DEC-31 are recorded in 07-decision-register." Superseded by DEC-33: "Decisions DEC-01–DEC-32 are recorded in 07-decision-register." Superseded by DEC-62: "Decisions DEC-01–DEC-33 are recorded in 07-decision-register."

P: Version 0.3 applies DEC-28 and the findings of the independent review that concern this document. DEC-27 and DEC-28 are recorded in 07-decision-register. Section 7.3 lists the changes. (added 2026-12-02, R-001–R-053, DEC-28)

P: Version 0.4 applies DEC-29 and the re-check findings that concern this document. DEC-29 is recorded in 07-decision-register. Live events now carry identifiers only, and the client refetches through the API. Section 7.4 lists the changes. (added 2026-12-02, N-001, N-003, N-013, N-014, N-017, R-003, R-006, R-030, DEC-29)

DEC-31 marker part 4 applies the markers of DEC-31.2 and DEC-31.4 to this document (refer to 07-decision-register, section 5.10, marker progress). The P parts of AC-28 and AC-29 stayed P until the approver confirmed the DEC-31.4 scope (DEC-37.3). Parts that depended on another scope-note ID (LIF-03 or D-06) also stayed P. (added 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The P parts of AC-28 and AC-29 stay P until the approver confirms the DEC-31.4 scope. Parts that depend on another scope-note ID (LIF-03 or D-06) also stay P."

DEC-37 applies its markers to this document (07-decision-register, section 5.16). The changes are: (added 2026-12-06, DEC-37)

- DEC-37.3 confirms the DEC-31.4 scope note. The P parts of AC-28 and AC-29 are C. The parts that waited for LIF-03 or D-06 are C.
- DEC-37.8: the P rules of section 2.1 are C.
- DEC-37.4 adopts AT-16, AT-21, AT-22, AT-24 and AT-70–AT-90. A test part is C only if its source rule is C.
- The 5-second value in AC-27 stays P. The other parts marked P keep their own P sources.

Related documents:

| Topic | Where it lives |
|---|---|
| Okta sign-in, admission sequence, account changes, session policy, offboarding (AU-xx, SES-01 policy, OPS-02) | 04-non-functional-and-operations |
| Policy boundary and engineering contracts (ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, SES-01 implementation, CSP-01) | ARCHITECTURE.md |
| Task, board, publication and lifecycle behaviour (KX, FND, MY, NT, BK, ON, ACT, PUB, LIF, OPT), configurable fields (CF-xx), real-time behaviour (RT-xx), D-01, D-04, D-05 | 01-work-management |
| Reporting, including custom fields in reporting (RCF-xx) | 02-reporting |
| Functional acceptance tests that are not access tests, fixtures | 06-delivery-and-acceptance |

## 2 Canonical permission catalogue

C: Existing role and action decisions are preserved in the C rows below. P rows identify unresolved implementation or product policies. This is the canonical policy source. Other sections describe workflows and refer here. A proposal cannot override a confirmed rule until its linked decision is recorded.

C (DEC-31.4): AC-23–AC-27 are new rows. They implement the confirmed decisions DEC-16 (configurable fields) and DEC-17 (real-time). Their detailed rules are in sections 2.4 and 2.5. They do not change any C row. (added 2026-12-02, DEC-16, DEC-17) C (DEC-37.3): AC-24 and AC-25 are C. AC-27 keeps one P part, the 5-second value in rule 18. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: AC-23–AC-27 are new proposed rows." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "AC-24, AC-25 and AC-27 keep P parts, which sections 2.4 and 2.5 mark. These parts wait for a scope-note ID (LIF-03, D-06 or AC-29), or they are the 5-second value in AC-27."

C (DEC-37.3): AC-28 and AC-29 are new rows from the independent review. AC-28 orders protected writes against concurrent policy changes. AC-29 makes the client remove data that the user can no longer read. Their detailed rules are in sections 2.8 and 2.9. They do not change any C row. (added 2026-12-02, R-009, R-014) AC-28 and AC-29 are scope-note IDs of DEC-31.4. DEC-37.3 confirms that scope, so their P parts are C. C (DEC-29.5, DEC-02, DEC-05, AC-27 by DEC-31.4): The parts of AC-28 and AC-29 that these decisions or rules decide are C. Sections 2.8 and 2.9 mark them. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: AC-28 and AC-29 are new proposed rows from the independent review." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P", and "Their P parts stay P until the approver confirms the DEC-31.4 scope."

| ID | Basis | Policy | Actor, resource and action rule |
| :---- | :---: | :---- | :---- |
| AC-01 | C | Admission and role | Assigned Okta users receive a Portfolio viewer profile at first successful sign-in. Service administrators grant Contributor access locally. Admission, membership and project grants never confer a higher role. |
| AC-02 | C | Portfolio viewer reads | Read permitted project overview/details, progress updates, risks/issues and project task aggregates. Deny task records, discussions, project/team boards and operational/team detail reports, including direct requests. No business-data writes. C (DEC-32.2): A Portfolio viewer can list and read the teams that are not retired, with the team name and status only. The viewer sees no members, memberships or grants of a team. Team boards and team detail reports stay denied, as above. (added 2026-12-04, DEC-32) |
| AC-03 | C | Project visibility | Projects are organisation-visible by default. A restricted project grants access to named people and/or selected teams, subject to role limits. Service administrators can access every project. C (DEC-32.1): A grant to a retired team gives no access (AC-04). (added 2026-12-04, DEC-32) |
| AC-04 | C / P | Visibility evaluation | P: Owner access, named grants and membership of granted teams are additive. Project tasks/comments/updates/risks inherit project visibility, with role limits. C (AC-18 by DEC-01, NT-02 by DEC-03): Assignment or responsible-team membership alone never grants restricted-project access. C (POL-01 and POL-02 by DEC-07, DEC-09): Apply current suspension, role, grant and membership state at each protected request. C (DEC-32.1): A grant to a retired team and membership of a retired team give no access. This applies to team grants and to the team membership conditions of AC-17 and AC-18. Retiring a team removes this access at the next protected request. (added 2026-12-04, DEC-32) C (AC-01, AC-02, DEC-09): Suspension and application-role restrictions take precedence over ownership, grants and membership. An owner must be an enabled Contributor/administrator to exercise owner business-write powers. P: Preserve ineligible ownership for remediation without restoring rights. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-05 | C | Create project | Any Contributor/administrator can create a project. The creator is its initial accountable owner. OPT-02 (see 01-work-management) is an unapproved convenience amendment, not the current rule. DEC-31.1 does not adopt OPT-02 (DEC-13). (revised 2026-12-04, DEC-31) |
| AC-06 | C | Create project task | A Contributor/administrator who can view the project can create a task in it. Lifecycle validation is separate in AC-19 (C / P). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Proposed lifecycle validation is separate in AC-19." |
| AC-07 | C | Create operational task | Contributor/administrator is the required role. One responsible team is required. The previously unspecified destination-access condition is in AC-17 (C, DEC-01). Do not interpret this role rule as approving every team's operational access. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The previously unspecified destination-access condition is proposed in AC-17." |
| AC-08 | C | Edit tasks and move cards | Any Contributor/administrator who can view the task can edit it or change workflow state, regardless of assignment or team. The project-link exception in AC-15 overrides ordinary task editing. The lifecycle rules in AC-19 (C / P) and the operational transfer rules in AC-17 (C) also apply. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Proposed lifecycle and operational transfer rules also need approval." |
| AC-09 | C | Task discussion | Contributors/administrators with task access can add comments. An author with that role and access can edit their own comments. Administrators can hide comments while retaining records. |
| AC-10 | C | Project fields and updates | Only the project owner and service administrators manage project fields and written progress updates. Viewer read scope does not confer editing rights. |
| AC-11 | C | Risks and issues | Only the project owner and service administrators manage risks/issues. A named responsible person is not thereby an editor. OPT-01 (see 01-work-management) requires explicit approval to delegate limited fields. DEC-31.1 does not adopt OPT-01 (DEC-12). (revised 2026-12-04, DEC-31) |
| AC-12 | C | Owner and project access | The project owner and service administrators manage project owner and access grants. Ownership is a project relationship, not an application role. C (DEC-62.4): A visibility change (AC-03) is part of project access management. It has its own route. LIF-03 allows it on an archived project. P (spec 147, DEC-62.18): The project update does not change the visibility. (added 2026-12-29, DEC-62) |
| AC-13 | C | Project archive/restore | The project owner and service administrators can archive or restore the project. The independent task/parent archive effects are in 01-work-management, D-04 and D-06 (C / P). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Independent task/parent archive effects remain proposed." |
| AC-14 | C | Task archive/restore | A Contributor/administrator with task access can archive or restore the task. Archived state never broadens visibility. State-dependent edit restrictions are separate in AC-19 (C / P). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "State-dependent edit restrictions are proposed separately." |
| AC-15 | C | Change project link | Operational to project: target owner or administrator. Project to operational: source owner or administrator. Project A to B: owner of both projects or administrator. Ordinary task edit permission is insufficient. This applies to every write path. |
| AC-16 | C | Users, teams and memberships | Service administrators manage local users, roles, teams and memberships. Administrators have global project management authority. Automatic Okta group-to-team synchronisation is not selected. |
| AC-17 | C (DEC-01) | Operational task access | Operational tasks, discussion and counts are visible only to Contributors who belong to the responsible team, and to service administrators. Creating or re-teaming operational work requires destination-team membership or administrator authority. Newly selected operational assignees must be enabled eligible members of that team. A project-link change still needs AC-15 and destination eligibility. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-18 | C (DEC-01) | Team board/report entry | Only Contributor members of the selected team and service administrators can open its board, dashboard or team report. Then filter every project task by project visibility. Nonmembers retain access to permitted project tasks through project boards, search and My tasks. Team membership never opens a restricted project. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-19 | C | Lifecycle and archived work | C (LIF-01, LIF-02, DEC-04): Apply LIF-01/LIF-02 (see 01-work-management) to ordinary writes, with their explicit restore/access/ownership and published-content correction exceptions. Role permission alone does not bypass a closed or archived state. C (LIF-03, DEC-37.3): The action-by-state matrix LIF-03 (see 01-work-management) is the canonical source for lifecycle actions. Where LIF-01 or LIF-02 seem to differ from LIF-03, LIF-03 applies. This includes the administrator hide-comment action on closed and archived work (AC-09). (revised 2026-12-02, N-014, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P", the marker "P" and "This part stays P until the approver confirms the DEC-31.4 scope (LIF-03)." |
| AC-20 | C (DEC-02) | Correct or withdraw publication | Project owner/administrator can correct or withdraw published updates/risks under PUB-01–PUB-03 (see 01-work-management). Only administrators can restore withdrawn publication or read retained previous/withdrawn bodies and full audit. Ordinary readers see currently published content only. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-21 | C | Personal work and notifications | C (MY-01, NT-01–NT-03 and FND-01 by DEC-03): Contributors/administrators can use My tasks and their own in-app inbox. Every row, label and count requires current task access. No recipient can read another person's inbox. Search returns only the record types and fields allowed for the actor. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-22 | C | Activity and retained audit | C (ACT-01 by DEC-05): Task readers can read safe current-scope activity. Administrators can inspect full retained audit. Prior project/team labels and hidden text are never exposed through ordinary history when the reader lacks current authority. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-23 | C (DEC-31.4) | Define organisation custom fields | Only service administrators can create, change, retire, restore or promote organisation custom field definitions. This includes the "Contributors only" mark, display settings and select options. Detail in section 2.4. (added 2026-12-02, DEC-16) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-24 | C (DEC-31.4, DEC-37.3) | Define project custom fields | Only the project owner and service administrators can create, change, retire or restore that project's custom field definitions. The owner must be an enabled Contributor/administrator (AC-04). Only users who can read the project can read its field definitions. Detail in section 2.4. (added 2026-12-02, DEC-16) C (DEC-37.3): The LIF-03 part of section 2.4, rule 9 is C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P (DEC-31.4)" and "P: The LIF-03 part of section 2.4, rule 9 stays P." |
| AC-25 | C (DEC-31.4, DEC-37.3) | Read and edit custom field values | A custom field value follows its record. Editing a value needs the same authority as editing the record: task values AC-08, project values AC-10, risk/issue values AC-11. Portfolio viewers can read values on projects and risks/issues they can read, except fields marked "Contributors only". Viewers never see task field values or task field definitions. Detail in section 2.4. (added 2026-12-02, DEC-16) C (DEC-37.3): The LIF-03 part of section 2.4, rule 14 and the D-06 part of rule 20 are C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P (DEC-31.4)" and "P: The LIF-03 part of section 2.4, rule 14 and the D-06 part of rule 20 stay P." |
| AC-26 | C (DEC-31.4) | Person custom fields | A person field can list only enabled users. Selecting a person in a field never grants access to the record, the same as assignment (AC-04). Inactive people stay stored and show as inactive. Detail in section 2.4. (added 2026-12-02, DEC-16) Any Contributor/administrator who can edit the record can use the person picker for that record. The picker shows name and team only. (revised 2026-12-02, R-030, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AC-27 | C / P (DEC-31.4) | Real-time event authorisation | Every live event goes through the same policy boundary as a request (POL-01). A live event is an invalidation event. It carries only identifiers and a coarse change type. It never carries field values. The server sends an event only to a recipient who is entitled to read the task in its old or new scope at send time. An event can name only a task that the recipient is entitled to read. The client then refetches through the API, which applies POL-01. The server checks each event against committed access state immediately before it hands the event to the connection. Operational-task and restricted-project rules apply. When access changes, the server re-checks open subscriptions and closes those that the user can no longer read. Closure completes within the closure deadline after the access change commits (P: 5 seconds). Session expiry or suspension closes the connection. Clients never receive sequence numbers. There is no event replay. Detail in section 2.5. (added 2026-12-02, DEC-17) (revised 2026-12-02, R-001, R-003) (revised 2026-12-02, N-001, R-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "Closure completes within 5 seconds after the access change commits." |
| AC-28 | C (DEC-37.3) | Write authority under concurrent policy change | The server must check the authority for a protected write inside the transaction that makes the write. The server must order a concurrent change to suspension, role, membership, grant, ownership or lifecycle state with the write. The result must never depend on timing. Detail in section 2.8. (added 2026-12-02, R-009) AC-28 is a scope-note ID of DEC-31.4. DEC-37.3 confirms that scope. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P" and "It stays P until the approver confirms the DEC-31.4 scope." |
| AC-29 | C | Client purge of unreadable data | C (DEC-37.3): When a user loses read access to a card, field or protected historical value, the client must remove it. This applies to every cache, open view, queued update and tab. C (DEC-29.5, ARCHITECTURE.md, section 6.6, Browser state): Sign-out and account switch must remove all cached application data. Detail in section 2.9. (added 2026-12-02, R-014) URLs and history state hold IDs only. On sign-out or account switch, the client clears history state, cached pages and stored query data before it renders anything. Authenticated responses use `Cache-Control: no-store`. (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P", the marker "P" of the first two sentences and "These parts stay P until the approver confirms the DEC-31.4 scope." |

C (DEC-22, DEC-23, DEC-24, DEC-27): Section 2.6 adds notes on AC-10 for the manual RAG rating (DEC-22) and on AC-08 for manual card order and board sorting (DEC-23, DEC-24). These notes do not change the C rows. (added 2026-12-02, DEC-22, DEC-23, DEC-24) Section 2.6 marks the parts that stay P. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (ID-01 by DEC-06, OPS-02 by DEC-09): Section 2.7 adds a note on AC-16 for administrator bootstrap and last-administrator recovery. The note does not change the C row. (added 2026-12-02, R-036) Section 2.7 marks the parts that stay P. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

### 2.1 How to apply the project-link exception

C: AC-15 defines the three project-link cases. Every ordinary task-edit pathway remains subject to that action-specific authority.

C (DEC-37.8): Preserve task identity and discussion during an authorised project-link move. Apply destination visibility and re-evaluate assignment eligibility. Show the destination scope before saving, especially when access broadens. C (DEC-01, DEC-04, selected by DEC-31.1): AC-17 gives the operational destination rules. LIF-01 and LIF-02 apply to the current closed/archive state (see 01-work-management). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Operational destination rules remain subject to DEC-01. DEC-04 applies to the current closed/archive state (see 07-decision-register)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first three sentences was "P".

C (DEC-37.8): The actor must be able to read the task before any project-link change. This applies in all three AC-15 directions, to the link endpoint and to a general task update. Ownership of the target project alone is not enough. C (AC-17, DEC-01): For an operational source task, AC-17 also applies. C (DEC-37.8): A denied request gets the same response as for a missing task. (added 2026-12-02, R-008) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: For an operational source task, AC-17 also applies." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first three sentences and of the last sentence was "P".

C (DEC-37.8): When a move widens the task's audience, the confirmation must show what becomes visible to the destination readers before the move saves. This includes the description and comments. The preview must show only content that the actor can read. 01-work-management defines the preview. (added 2026-12-02, R-008) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

### 2.2 Consequences of the accepted model

C: Role grants, visibility grants and project ownership are distinct. AC-01–AC-16 preserve the accepted model. C (DEC-07, selected by DEC-31.1): POL-01/POL-02 (see ARCHITECTURE.md) mandate one server enforcement boundary for these rules and every approved amendment. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: POL-01/POL-02 (see ARCHITECTURE.md) mandate one server enforcement boundary for these rules and every approved amendment."

C (DEC-19, POL-01 by DEC-07): The web UI uses only the documented, versioned JSON API (DEC-19). The service layer behind that API is the enforcement boundary. Every API endpoint, live-event delivery and background job must use the POL-01 selectors and action checks. React UI controls are never part of the protection. (revised 2026-12-02, DEC-15, DEC-17, DEC-19) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DEC-19): External program access (personal access tokens, service accounts, scopes, webhooks) is deferred (DEC-19). When it is added, it must use the same AC catalogue and the same policy boundary. P: A token scope can only narrow the permissions of its user. It must never widen them. (added 2026-12-02, DEC-19) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of the first two sentences was "P".

### 2.3 Terminology: "project fields"

The phrase "project fields" has two meanings in the document set. Read it as follows in this document:

- **Project information** means the built-in project data in PR-02 (name, dates, priority, status and similar). AC-10 uses "project fields" in this sense. The C wording of AC-10 is unchanged.
- **Project custom field** means a custom field that a project owner or administrator defines for that one project (CF-01, DEC-16). AC-24 governs these definitions.
- **Organisation custom field** means a custom field that an administrator defines for the whole organisation. AC-23 governs these definitions.
- A **custom field value on a project record** is always an organisation custom field value, because project custom fields target only tasks or risks/issues (CF-02). AC-25 applies AC-10 to edit it.

P: The document set now uses **standard project fields** for the built-in project information (PR-02, AC-10). The second custom field tier is always a **project custom field**, never a "project field". The C wording of AC-10 is not changed. (revised 2026-12-02, Brief addendum 2)

### 2.4 Configurable-field permission detail (AC-23–AC-26)

C (DEC-31.4): The rules in this section are C, except three parts. They implement CF-07 and CF-08 (see 01-work-management) and DEC-16. The field model, field types, limits and display rules are in 01-work-management (CF-01–CF-14). Reporting behaviour is in 02-reporting (RCF-01–RCF-06). C (DEC-37.3): These three parts waited for a scope-note ID. DEC-37.3 confirms the DEC-31.4 scope, so they are C (revised 2026-12-06, DEC-37). Superseded by DEC-37: "P: These three parts wait for a scope-note ID. They stay P until the approver confirms the DEC-31.4 scope". The three parts are:

- the Completed and Cancelled part of AC-24 rule 9 (LIF-03)
- the LIF-03 part of AC-25 rule 14
- the effect on child records in AC-25 rule 20 (D-06).

(revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P."

C (DEC-37.3): DEC-37.3 confirms the DEC-31.4 scope. The three parts above are now C. All rules in this section are C. (added 2026-12-06, DEC-37)

#### AC-23 Organisation custom field definitions

1. Only a service administrator can create an organisation custom field.
2. Only a service administrator can change its label, help text, type settings, select options, display order, "show on cards", "show in summary", "required when created" or "Contributors only" mark.
3. Only a service administrator can retire or restore an organisation custom field (CF-09).
4. Only a service administrator can promote a project custom field to an organisation custom field (CF-14).
5. Only a service administrator can start a safe type conversion or a select-option removal with value mapping (CF-10).
6. A background job that maps option values must run with the requesting administrator as its explicit actor (POL-01).
7. The administrator audit records every definition change (CF-12).
8. The server must deny a Contributor or Portfolio viewer request to change a definition, including a direct API request.
9. Any signed-in user can read the definitions of organisation custom fields whose values that user can read (AC-25). A Portfolio viewer must not receive task field definitions or "Contributors only" definitions.

#### AC-24 Project custom field definitions

1. The project owner and service administrators can create, change, retire and restore the project's custom field definitions.
2. The project owner and service administrators can choose which project custom fields show on cards on that project board (CF-06).
3. The owner can exercise this power only while they are an enabled Contributor/administrator (AC-04).
4. Other Contributors with project access can read the definitions. They cannot change them.
5. A project custom field definition belongs to one project. Its label, help text and select options are project data. They inherit the project's visibility (AC-03, AC-04).
6. A user who cannot read the project must not receive any of its field definitions. This applies to API responses, filter choices, team boards, search, reports, exports, error messages and live events.
7. Team boards and organisation-wide filters must not offer project custom fields (CF-06, CF-13).
8. A project custom field definition can never apply to a task or risk/issue of another project.
9. C (LIF-02, DEC-04): AC-19 applies to definition changes, according to the project's lifecycle state. On an archived project, definition changes are blocked. C (LIF-03, DEC-37.3): On Completed and Cancelled projects, the action-by-state matrix LIF-03 applies (see 01-work-management). (revised 2026-12-02, R-026, R-053) (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P", and "This part stays P until the approver confirms the DEC-31.4 scope."
10. Promotion to an organisation custom field (CF-14) is an administrator action under AC-23. The promotion preview must state that the label and options become visible across the organisation. Stored values stay on their records and keep the record's visibility.

#### AC-25 Reading and editing custom field values

Reading:

1. A user can read a custom field value only if the user can read the record that holds it. AC-02, AC-03, AC-04, AC-17 and AC-18 apply without change.
2. A Portfolio viewer can read organisation custom field values on projects that the viewer can read.
3. A Portfolio viewer can read organisation and project custom field values on risks/issues that the viewer can read.
4. A Portfolio viewer must never receive task custom field values. This applies to organisation and project custom fields on project tasks and operational tasks.
5. A field marked "Contributors only" is readable only by Contributors and administrators who can read the record.
6. The server must leave every "Contributors only" field out of every viewer response. This includes project and risk/issue detail, lists, viewer dashboards, viewer PDFs, viewer CSVs, filter choices, group-by choices and live events.
7. A Portfolio viewer must not be able to filter, sort or group by a "Contributors only" field. The server must treat such a field key in a viewer request as an unknown field. Otherwise, a viewer can possibly infer hidden values.
8. The "Contributors only" mark has no effect on task custom fields, because viewers never see task fields.
9. Retiring a field (CF-09) never widens access to its values.
10. A response must omit every field that the actor cannot read. The response must not show the field with an empty value, because an empty value discloses that the field exists.

Editing:

11. An organisation or project custom field value on a task needs AC-08 authority. Any Contributor/administrator who can view the task can edit it, regardless of assignment or team. On operational tasks, AC-17 also applies.
12. An organisation custom field value on a project needs AC-10 authority. Only the project owner and service administrators can edit it.
13. A custom field value on a risk/issue needs AC-11 authority. Only the project owner and service administrators can edit it. A named responsible person cannot edit it. OPT-01 does not extend to custom fields unless its approval says so.
14. C (LIF-01, LIF-02, DEC-04): Every value edit is also subject to the lifecycle and archive write locks (LIF-01, LIF-02). C (AC-19, LIF-03, DEC-37.3): AC-19 applies these locks, with LIF-03 as the canonical rule. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Every value edit is also subject to AC-19 (lifecycle and archived state)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (AC-19)", and "This part stays P until the approver confirms the DEC-31.4 scope (LIF-03)."
15. A Portfolio viewer cannot edit any custom field value.
16. The server must reject an edit to a retired field.
17. The server must reject an edit that names a project custom field key of a different project. The response must be the same as for an unknown key. It must not disclose the other project's field.
18. A general update that contains several custom field values is atomic. If the actor cannot edit one value, the server must reject the whole request (as for AC-15).
19. The "Contributors only" mark controls reading only. It does not change who can edit a value.

Disclosure revision:

20. These changes must increment the disclosure revision (JOB-04, see ARCHITECTURE.md) in the same transaction:
    - setting or clearing the "Contributors only" mark
    - retiring or restoring a field
    - promoting a project custom field to an organisation custom field
    - archiving or restoring a task or a project. C (D-06, DEC-37.3): This includes the effect on child records (D-06, see 01-work-management). (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P", and "This part stays P until the approver confirms the DEC-31.4 scope."
    - adding or removing a project access grant, named or team (AC-03, AC-12)
    - changing a project's visibility between organisation-visible and restricted (AC-03)
    - changing the project owner (AC-12)
    - adding or removing a team membership (AC-16)
    - C (DEC-33): retiring a team (AC-04, AC-16, DEC-32.1) (added 2026-12-04, DEC-33)
    - changing a user's application role (AC-01, AC-16)
    - suspending a user or lifting a suspension
    - changing a task's scope: its project link (AC-15) or its responsible team (AC-17)
    - correcting, withdrawing or restoring published text (AC-20, PUB-01).

    C (BK-01, DEC-05): A change made by a bulk action (BK-01) counts the same as a single change. C (D-06, DEC-37.3): A change made as a parent archive effect also counts the same. (revised 2026-12-02, R-006) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "A change made by a bulk action (BK-01) or as a parent archive effect counts the same as a single change." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)", and "This part stays P until the approver confirms the DEC-31.4 scope."

    This list is the complete and authoritative list of disclosure revision triggers. JOB-04 refers to it. Before a new trigger is implemented, it must be in this list. (revised 2026-12-02, R-006, DEC-29)
21. The server must refuse the download of a report or export that was generated before the change. The user is invited to regenerate it (JOB-04). A report or export requested before the change must never be published or downloaded under the old revision. This applies to queued, running and completed jobs. The server checks the revision and the requesting actor at publication and at download (JOB-04). (revised 2026-12-02, R-006) The actor check covers enabled state, application role and current read scope for the report or export. (revised 2026-12-02, R-006, DEC-29)

Activity:

22. AC-22 applies to value changes in task activity (CF-12, ACT-01). A reader sees the before and after values only when the reader can read that field now.
23. After an authorised project-link move (AC-15), the values of the source project's custom fields are removed from the task (CF-17, DEC-28). Only administrators can inspect them, in the full retained audit. Task detail, activity, API responses, exports and live events must not show them to any other reader. This holds even after a field promotion. (revised 2026-12-02, R-007, R-053, DEC-28)

#### AC-26 Person custom fields

1. The candidate list for a person field contains enabled users only (CF-08). It must not contain suspended or deactivated users.
2. The candidate list is a "Get selectable people/teams" read (see 01-work-management). It must not expose any hidden project details, labels or counts.
3. Selecting a person in a person field never grants that person access to the record. This holds for every role and every project visibility.
4. Selecting a person in a person field is not an assignment. It does not make the task appear in that person's My tasks (MY-01). It does not create a notification (NT-01). It does not make the person an eligible assignee for ON-02 or ON-03.
5. A person field value is shown only to users who can read the field (AC-25). The selected person sees the value only if that person can read the record and the field.
6. A person who becomes inactive stays stored in the value and shows as inactive. The server must reject a new selection of an inactive person.
7. Removing a person's access to the record does not remove that person from the value. It also does not restore access later.
8. Picker authority: any Contributor/administrator who can edit the record can request the candidate list for a person field on that record. For a new record, the actor must be able to create the record. The request names the field and the record, or the project and record type for a new record. The server checks edit authority for that field on that record under AC-25 rules 11–14. Other requests get the same response as for a missing record. (added 2026-12-02, R-030, DEC-29)
9. Each candidate shows name and team only. The picker never shows email (CF-16). (added 2026-12-02, R-030, DEC-29)

### 2.5 Real-time event authorisation detail (AC-27)

C (DEC-31.4): The rules in this section are C, except three parts. They implement DEC-17 and RT-01–RT-07 (see 01-work-management). The transport (WebSocket, event fan-out, transactional outbox) is described in ARCHITECTURE.md. (revised 2026-12-02, DEC-29) P: These three parts stayed P. Since DEC-37.3, only the first stays P (revised 2026-12-06, DEC-37). Superseded by DEC-37: "P: These three parts stay P". The three parts are:

- the 5-second value in rule 18, an existing P exception (07-decision-register, section 5.10)
- the client removal of data in rule 15 (AC-29)
- the purge of cached data in rule 19 (AC-29).

The AC-29 parts are C (DEC-37.3). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The AC-29 parts stay P until the approver confirms the DEC-31.4 scope."

C (DEC-37.3): DEC-37.3 confirms the DEC-31.4 scope. The two AC-29 parts above are now C. Only the 5-second value in rule 18 stays P. (added 2026-12-06, DEC-37)

Invalidation model (DEC-29): a live event carries only identifiers and a coarse change type, never field values. Examples are "task T changed", "task T left this board" and "board B column C changed". The client refetches the named view or record through the normal API, which applies POL-01. The server sends no field-filtered content, keeps no per-connection delivered sets and does not replay events. An event can name only a task that the recipient is entitled to read. Naming such a task is not a disclosure, even if the recipient never loaded it. (added 2026-12-02, N-003, DEC-29)

Subscriptions:

1. A live connection must use the same application session as API requests (SES-01). The server must refuse the connection if the session is not valid or the user is suspended.
2. A subscription to a board, task or project page is a protected read. The server must apply the same rules as the matching API read (AC-02, AC-04, AC-17, AC-18).
3. A Portfolio viewer can subscribe only to project pages that the viewer can read. The server must deny a viewer subscription to a project board, team board or task.
4. A denied subscription must return the same non-disclosing response as a subscription to a record that does not exist.

Event delivery:

5. The server must check each event against committed access state immediately before it hands the event to the recipient's connection. A channel subscription alone is not authority to receive an event. The server must check a queued event that it did not yet hand to the connection against the access state committed at hand-off. There is no grace period based on an access revision that the server observed. A frame that was already handed to the network before a revocation committed can still arrive. This is the accepted boundary (rule 24). (revised 2026-12-02, R-003) (revised 2026-12-02, N-001, R-003, DEC-29)
6. An event must contain only identifiers and a coarse change type. It must never contain field values, titles, names, text or counts. The refetch applies the AC-25 field rules, including "Contributors only". (revised 2026-12-02, DEC-29)
7. A team board event for a task in a restricted project must go only to recipients who can read that project (AC-18).
8. An operational task event must go only to Contributor members of the responsible team and to service administrators (AC-17).
9. A project page event for a Portfolio viewer names only the project and a coarse change type. The server sends it only when data that the viewer can read on that page changes. That data is project information, progress updates, risks/issues, readable custom field values and aggregate task counts (D-03.C). It must not carry task IDs, titles or any other task data. (revised 2026-12-02, DEC-29)
10. A comment event names only the task. The refetch applies the hidden-comment rule. Readers receive a placeholder. Retained text stays administrator-only (AC-09, AC-20). (revised 2026-12-02, DEC-29)
11. A withdrawn progress update or risk/issue produces an event without text. The refetch returns only currently published content (AC-20, PUB-01). (revised 2026-12-02, DEC-29)
12. When a task leaves a board or view (move to another project or team, archive or access change), the server can send "task T left this board". It sends this event only to a recipient who is entitled, at send time, to read T in its old scope or its new scope. This holds even if the recipient never loaded T. Naming T is then not a disclosure. The event must not name the destination project or team. A recipient who is not entitled to read T in either scope receives no event that names T. (revised 2026-12-02, R-002) (revised 2026-12-02, N-003, DEC-29)
13. A notification event names only the recipient's own inbox and goes only to that recipient (AC-21). The client refetches the inbox and the unread count. The unread count must use current task access. (revised 2026-12-02, DEC-29)
14. Anything that a recipient can observe must not disclose the number or timing of events that were not sent to that recipient. Events carry no sequence number, event count or resume token. There is no event replay. The disclosure revision and other global access signals stay inside the server. They are never sent to a client. (revised 2026-12-02, R-001) (revised 2026-12-02, N-003, DEC-29)
15. After a reconnect, the client refetches its open views through the API (RT-07). The refetch applies the recipient's current access. A view that the recipient can no longer read gets the non-disclosing response. C (AC-29, DEC-37.3): The client removes the data of that view (AC-29). (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "A view that the recipient can no longer read gets the non-disclosing response, and the client removes its data (AC-29)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P", and "This part stays P until the approver confirms the DEC-31.4 scope."
16. The server can reuse a cached authorisation result for a subscription only after a check immediately before hand-off. The check must show that the committed disclosure revision (JOB-04) and the user's session state are unchanged. (revised 2026-12-02, N-001, DEC-29)

Access change and session end:

17. These events must cause the server to re-check every open subscription of the affected users:
    - a role change
    - a suspension
    - a grant change
    - a team membership change
    - C (DEC-33): a team retirement (added 2026-12-04, DEC-33)
    - a project owner or visibility change
    - an increment of the disclosure revision.
18. The server must close each subscription that the user can no longer read. After the access change commits, the server must not hand another event to the connection under the old authority. The check before hand-off in rule 5 is the primary control. Closing the subscription is the second control. The server must close the subscription within the closure deadline after the access change commits (P: 5 seconds). This deadline also applies when the event fan-out is slow or unavailable. If the server cannot confirm current access within the deadline, it must close the connection. Frames handed to the network before the commit are covered by rule 24. (revised 2026-12-02, R-003) (revised 2026-12-02, N-001, R-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The server must close the subscription within 5 seconds after the access change commits."
19. When a subscription is closed for access loss, the client must show a non-disclosing message and reload the view. C (AC-29, DEC-37.3): The client also purges cached data under AC-29. (revised 2026-12-02, R-014) (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P", and "This part stays P until the approver confirms the DEC-31.4 scope."
20. Removing one access route keeps a subscription that another valid route still allows (D-02).
21. When the idle or absolute session deadline passes, the server must close the connection without waiting for the next event (SES-01).
22. Suspension must close the user's connections. Local sign-out must close the session's connections.
23. Live traffic, received events and heartbeats are never user activity for the session idle clock (RT-05, SES-01).
24. A frame that the server handed to the network before a revocation committed can still arrive after the commit. This is the accepted boundary. Events that were already delivered cannot be recalled. The next refetch or event must use current access (D-02). (revised 2026-12-02, N-001, R-003, DEC-29)

Out of scope:

25. Presence and typing indicators are not in the first release (RT-07). If they are added later, they must obey the same rules.
26. Live streaming for external programs is deferred (DEC-19).

### 2.6 Manual RAG rating and manual card order (AC-10, AC-08)

C (DEC-22, DEC-23, DEC-24, DEC-27, PR-05, KX-10, KX-11 and the rank and sort design by DEC-31.4): The rules in this section are C, except the parts marked P. They apply AC-10 and AC-08 to the confirmed decisions DEC-22 (manual RAG rating), DEC-23 (manual card order) and DEC-24 (board Sort by). The behaviour rules are in 01-work-management (PR-02, PR-05, KX-04, KX-10, KX-11, CF-15). (added 2026-12-02, DEC-22, DEC-23, DEC-24) C (DEC-61.1, DEC-61.2): Notes 8 and 12 are C. C (LIF-03, DEC-37.3): The LIF-03 part of note 9 is C. No part of this section stays P. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: Notes 8 and 12 and the LIF-03 part of note 9 stay P." and "The LIF-03 part waits for a scope-note ID." (revised 2026-12-29, DEC-61) Superseded by DEC-61: "P: Notes 8 and 12 stay P. No C rule or selected DEC decides notes 8 and 12."

#### AC-10 note: manual RAG rating (DEC-22)

1. The manual RAG rating is a standard project field (PR-02). AC-10 governs who can set or change it.
2. Only the project owner and service administrators can set or change the RAG rating and its reason.
3. The owner can exercise this power only while they are an enabled Contributor/administrator (AC-04).
4. A non-owner Contributor and a Portfolio viewer cannot set or change the RAG rating. This includes direct API requests.
5. The lifecycle rules in AC-19 apply to a RAG change. PR-05 allows RAG changes on Completed and Cancelled projects. An archived project's RAG rating cannot be changed until the project is restored (DEC-27).
6. Portfolio viewers can read the current RAG rating, its reason, the date and who set it, wherever they can read the project (AC-02). Only the project owner and administrators can read the full RAG history (DEC-27). This includes dashboards, reports, PDFs, CSVs and live project page events (AC-27). The current-rating rule applies to all these outputs. RAG history means the earlier RAG entries. The server checks the RAG history audience against current ownership at each request. Non-owner Contributors, Portfolio viewers and former owners must not receive RAG history. This applies to direct API reads, project activity, exports and live-event refetches. (revised 2026-12-02, R-004) (revised 2026-12-02, DEC-29)
7. A user who cannot read the project must not receive its RAG rating or reason. This includes RAG filter results, M-09 counts and exports.
8. C (DEC-61.1): Setting or changing the RAG rating never grants or removes access. (revised 2026-12-04, DEC-31) (revised 2026-12-29, DEC-61) Superseded by DEC-61: the marker was "P".

#### AC-08 note: manual reorder and board Sort by (DEC-23, DEC-24)

9. A manual reorder (KX-10) is a card move for authority purposes. It needs AC-08 authority: any Contributor/administrator who can view the task. C (LIF-01, LIF-02, DEC-04): For lifecycle state, AC-19 applies. C (LIF-03, DEC-37.3): The action-by-state matrix LIF-03 also applies (see 01-work-management). (revised 2026-12-02, R-026) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "For lifecycle state, AC-19 and the action-by-state matrix LIF-03 apply (see 01-work-management)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P", and "This part stays P until the approver confirms the DEC-31.4 scope (LIF-03)."
10. On operational tasks, AC-17 also applies. On team boards, AC-18 also applies.
11. A Portfolio viewer cannot reorder or move cards. This includes direct API requests (AC-02).
12. C (DEC-61.2): A request that names a neighbour card that the actor cannot read must get the same response as for a missing card. (revised 2026-12-04, DEC-31) (revised 2026-12-29, DEC-61) Superseded by DEC-61: the marker was "P".
13. A reorder response or live event must not disclose hidden cards, their positions or their number. This applies also to "Move to top" and "Move to bottom", which work on the whole column. Responses and live events must not carry rank values or rerank data. The server sends the order of the cards that the actor can read, for example the neighbouring readable card IDs. A hidden insert, a hidden reorder or rank maintenance must not change anything that a user can observe. This applies while the user's readable order is unchanged. (revised 2026-12-02, R-005)
14. AC-27 applies to live reorder events. Only recipients who can read the task receive them.
15. Board Sort by (KX-11) changes nothing stored. It needs only read access to the board.
16. Sort by offers only fields that the user can read on that board (AC-24 rule 7, AC-25). A sort must not disclose hidden records or hidden values.

### 2.7 Administrator bootstrap and recovery (AC-16 note)

C (ID-01 by DEC-06, OPS-02 by DEC-09): The rules in this section are C, except the parts marked P. They apply AC-16 and AC-01 to the first administrator and to the loss of the last administrator. ARCHITECTURE.md describes the operator command (ID-01). The C rows do not change. (added 2026-12-02, R-036) P: Rule 4, rule 7, the issuer check in rule 3 and the audit fields in rule 8 stay P. No C rule or selected DEC decides them. C (DEC-41.2): The downgrade parts of rule 9 are C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P." (revised 2026-12-07, DEC-41) Superseded by DEC-41: "P: Rule 4, rule 7, the issuer check in rule 3, the audit fields in rule 8 and the downgrade parts of rule 9 stay P."

1. The first service administrator is created only by an operator command on the host. Sign-in never creates an administrator.
2. This command is the only exception to Viewer-first admission (AC-01). An ordinary first sign-in never grants administrator privilege, even when no administrator exists.
3. The operator gives the Okta issuer and subject of the person. P: The command must reject an issuer that is not the configured Okta issuer. (revised 2026-12-04, DEC-31)
4. P: The operator must confirm the subject in the Okta administration console before running the command. (revised 2026-12-04, DEC-31)
5. If no profile exists for that issuer and subject, the command creates one with the administrator role. If a profile exists, the command gives it the administrator role.
6. The command must not change any other user. A rerun with the same issuer and subject must not create a second profile.
7. P: The command must refuse a suspended profile. Lifting a suspension is a separate, audited administrator action. (revised 2026-12-04, DEC-31)
8. The administrator audit records each run. P: The audit entry holds the host account, the time, the issuer and the subject. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The administrator audit records each run, with the host account, the time, the issuer and the subject."
9. An administrator can suspend any administrator, including the last enabled one. The service must never block an urgent suspension. C (DEC-41.2): An administrator can downgrade any administrator, except the last enabled administrator. The service refuses the downgrade of the last enabled administrator (`409 last_administrator`). This also applies to an administrator's own role. The operator command can still create an administrator (rule 10). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "An administrator can suspend or downgrade any administrator, including the last enabled one." (revised 2026-12-07, DEC-41) Superseded by DEC-41: "P: An administrator can also downgrade any administrator, including the last enabled one. The UI must warn before the last enabled administrator is removed."
10. When no enabled administrator remains, the operator restores administrator access with the same command for a named person.

### 2.8 Write authority under concurrent policy changes (AC-28)

C (AC-28, DEC-37.3): The rules in this section are C. They apply to every protected write: API requests, bulk actions and background jobs that act for a user. ARCHITECTURE.md defines the mechanism (POL-01, POL-02, CON-01). (added 2026-12-02, R-009) AC-28 is a scope-note ID of DEC-31.4. DEC-37.3 confirms that scope. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The rules in this section are P, except rule 7." and "Its P rules stay P until the approver confirms the DEC-31.4 scope."

1. The server must evaluate the actor's authority inside the same database transaction that makes the write.
2. The evaluation must cover every policy input that the action depends on. These inputs are suspension, application role, team membership, project grant, project owner, project visibility, lifecycle state and archive state.
3. The server must order a concurrent change to one of these inputs with the write. Either the write commits first, or the policy change commits first and the write is checked against it.
4. The server must never check the write against a policy that a committed change already replaced.
5. When the policy change commits first and the actor loses authority, the server must reject the whole write with a non-disclosing error.
6. A write that commits before a revocation stays committed. The revocation applies from the next request (D-02).
7. C (BK-02, DEC-05): A bulk action checks every selected task in the same transaction (BK-02). If one item fails, the server rejects the whole batch. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
8. The server must order owner-only actions (AC-10–AC-13, AC-15) against a concurrent owner transfer in the same way.
9. A task revision check (CON-01) alone does not meet this rule, because the policy inputs are held in other records.

### 2.9 Client purge on access loss, sign-out and account switch (AC-29)

C (AC-29, DEC-37.3): The rules in this section are C. They complete AC-27 rules 18, 19 and 24 for data that is already in the browser. 01-work-management defines the board and editor behaviour (RT-02, RT-03). (added 2026-12-02, R-014) AC-29 is a scope-note ID of DEC-31.4. DEC-37.3 confirms that scope. C (DEC-29.5, DEC-02, AC-27 by DEC-31.4): The parts that these decisions or rules decide are C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All rules in this section are P." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The rules in this section are P, except the parts marked C." and "Its P parts stay P until the approver confirms the DEC-31.4 scope."

1. Partial access loss means that the user can still read a board, task or project page, but can no longer read part of it. That part can be a card, a field, a comment or a protected historical value.
2. C (DEC-37.3): On partial access loss, the server sends a purge control only to connections that have an affected authorised view open. This applies to Portfolio viewers as well as Contributors. The control goes only through the user's own live connection. C (AC-27 rules 6 and 14, DEC-29.1, DEC-31.4): It names only the affected view. It must not disclose the unreadable data. It never carries the disclosure revision or any other global access signal. C (DEC-37.3): Connections without an affected view receive nothing. The client refetches the view and removes everything that the refetch does not return. (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of the three sentences after "The control goes only through the user's own live connection." was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first three sentences and of the last two sentences was "P".
3. The client must then remove the unreadable data from its caches, open views, loaded pages, pending drag operations and open editors.
4. The client must discard live events and refetch results that it received under the old authority and did not yet apply. (revised 2026-12-02, DEC-29)
5. Every other tab of the same session must apply the same purge.
6. An open editor can keep the user's own unsaved input only when that input shows no data that the user can no longer read.
7. C (DEC-29.5, ARCHITECTURE.md, section 6.6, Browser state): On sign-out or account switch, the client must remove all cached application data in every tab. This includes browser storage and in-memory caches. The client must clear history state, cached pages and stored query data before it renders anything. C (DEC-37.3): The same applies on session expiry. (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "On sign-out, session expiry or account switch, the client must remove all cached application data in every tab." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P".
8. C (DEC-29.5): After an account switch, no data from the previous account must appear, even briefly. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
9. C (PUB-03, DEC-02): Content already shown and files already downloaded cannot be recalled (D-02). C (DEC-37.3): The purge applies to everything that the application still holds. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of the first sentence was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the second sentence was "P".
10. C (DEC-29.5): URLs and history return state hold record IDs only. They must never hold names, titles, field values or other record content. (added 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
11. C (DEC-29.5, ARCHITECTURE.md, section 6.6, Browser state): Authenticated responses use `Cache-Control: no-store`. Back and Forward navigation and a restored or suspended tab must not show content from a signed-out session or another account. The client checks the current session before it renders a restored page. (added 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

## 3 Visibility and shared records

The shared-record rule D-01, the archive rules D-04 and the concurrency rule D-05 are in 01-work-management.

**VS-01 · C.** Apply the default/restricted project visibility in AC-03. Project grants can name people, teams or both.

**VS-02 · C.** Apply the viewer boundary and task-edit authority in AC-02/AC-08, including direct requests.

C (POL-02 by DEC-07, DEC-19): A direct request means any call to the JSON API or the live-event connection that the UI does not make in normal use. The VS-02 rule applies to both. (added 2026-12-02, DEC-17, DEC-19) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

**D-02 · C / P.** P: Apply the additive visibility evaluation and inheritance in AC-04. The canonical catalogue defines role, grant, ownership and operational/team conditions. Do not maintain a separate permission algorithm here. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". The C parts are in the paragraphs that follow.

P: Use AC-04 for inherited project visibility. C (DEC-01): Use AC-17/AC-18 for the operational/team boundary. C (POL-01 by DEC-07): All reads, writes, boards, choices, counts, custom field values and live events pass through POL-01. C: Viewers remain excluded from task records and boards under AC-02. (revised 2026-12-02, DEC-16, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Use AC-04 for inherited project visibility and AC-17/AC-18 for the proposed operational/team boundary. All reads, writes, boards, choices, counts, custom field values and live events pass through POL-01."

C (AC-04, POL-01 and POL-02 by DEC-07): Apply local grant, role and membership changes at the next server permission check. P: Removing one grant leaves any other valid route intact. Removing the last route denies subsequent requests. C (PUB-03 by DEC-02, AC-27 rule 24 by DEC-31.4): Already delivered browser content cannot be recalled. The next load must omit it. C (AC-27 rules 17 and 18, DEC-31.4): Open live subscriptions are re-checked and closed under AC-27. (revised 2026-12-02, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DEC-62.3): An owner transfer requires an active Contributor/administrator and preserves owner access. The previous owner loses owner-only powers and retains visibility through other valid routes. The transfer adds no grant for the previous owner. C (DEC-10, MY-01 by DEC-03): Keep the assignee references of departed people as stored assignments (01-work-management, ON-02). P: Preserve the other historical user references. C (AC-04, NT-02 by DEC-03): An assignment never restores lost access or write privileges. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Preserve historical user references." and the marker of "An assignment never restores lost access or write privileges." was "P". (revised 2026-12-29, DEC-62) Superseded by DEC-62.3: the two owner transfer sentences had the marker "P".

**D-03.C · C.** Portfolio viewers can see project task counts without task access. Unauthorised projects remain excluded.

D-03.P · C / P. C (DB-05, M-07, DEC-10, 02-reporting task count field mappings): Count each eligible task once, regardless of assignees or board appearances. Project totals use the project's tasks. C (02-reporting, section 1, Team dashboard row): Team totals use permitted tasks whose responsible team matches. P: Empty totals show zero. C (POL-03, DEC-07): Label reader-specific team outputs Work you can access. Never expose hidden-work counts. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

P: A Portfolio viewer must not have a portfolio team filter (DB-06, see 02-reporting). A team filter shows which teams have work in a project, which is more than the D-03.C counts. The server must treat a team filter in a viewer request as an unknown parameter. (added 2026-12-02, R-031)

## 4 Audience and role decisions

C: About 50 people create projects/manage tasks and 200–300 may read the portfolio. The 20–30 concurrent-active-user estimate includes both groups. C (FIX-02 by DEC-14): Use 350 distinct accounts in the tests. This assumes that the groups are additional. Also use 30 active users in total, with a realistic read/write mix. P: 00-overview (glossary) gives the definition of an active user for the workload measurement. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Use 350 distinct accounts in the tests. This assumes that the groups are additional. Also use 30 active users in total, with a realistic read/write mix."

C: AC-01–AC-16 are the sole permission catalogue for these audiences. P: Implementation views and acceptance cases must reference the canonical policy IDs. Do not introduce independent conditions in this handover section.

C (DEC-01–DEC-05, DEC-31.4): The rows AC-17–AC-27 extend the catalogue in section 2. AC-27 keeps one P part, the 5-second value. C (DEC-37.3): AC-28 and AC-29 also extend it. They do not change the C rows. Implementation, tests and other documents must cite these IDs and must not define separate conditions. (added 2026-12-02, DEC-16, DEC-17) (revised 2026-12-02, R-009, R-014) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: The proposed rows AC-17–AC-29 extend the catalogue in section 2." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "AC-19, AC-24, AC-25 and AC-27 keep P parts. P: AC-28 and the P parts of AC-29 also extend it."

C: AC-01 applies to Viewer-first admission and local Contributor promotion. P: ON-01 improves onboarding. ON-02 handles owner/assignee remediation (see 01-work-management). For planned role downgrades, transfer ownership first. C (ON-02, OPS-02 by DEC-09): Urgent suspension must never wait for transfer. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "Urgent suspension must never wait for transfer." was "P".

C: AC-02 defines viewer counts and denied detail surfaces. Apply it equally to navigation and direct requests. P: Viewer-facing blocked-project links use owner-authored project context under PUB-04 (see 01-work-management).

## 5 Acceptance tests: access and identity

Use ordinary users, project owners and administrators as distinct test actors. Exercise protected operations directly as well as through the interface.

These tests describe future verification. They are not tests already run on an application. Functional tests are in 06-delivery-and-acceptance.

### 5.1 Access and identity tests from specification v1.11

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-14 | C | Given a restricted project, named-user grants and team grants are supported. A service administrator can view and manage it without a separate project grant. |
| AT-15 | P | Given a user who is neither owner nor administrator and has direct and team access, removing one route retains access. Removing the final route denies subsequent reads and writes, including direct task/comment requests. |
| AT-16 | C | Given an ungranted user, restricted project tasks do not appear on their team board, lists or counts. Being assigned a task or belonging to its responsible team does not grant project access. (AC-03, AC-04, AC-18, POL-01, DEC-37.4) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-17 | C | A Contributor who does not own every affected project cannot change a task's project. Target owner can attach. Source owner can detach. A → B requires both ownerships or administrator. |
| AT-18 | C | Given a permitted project-link change, task identity/comments persist and destination visibility applies. The same authorisation check runs if the link is submitted within a general task update. (AC-15, section 2.1, DEC-37.8) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-19 | C | An owner transfer selects an active Contributor/administrator and gives them owner powers. A former ordinary owner loses those powers. Current grants control any remaining visibility. (D-02, AC-12, DEC-62.3) (revised 2026-12-29, DEC-62) Superseded by DEC-62.3: basis "P". |
| AT-20 | C | Given a user assigned to the application in Okta, their first successful sign-in creates a service profile and admits them. No local invitation or manual admission approval is required. |
| AT-21 | C | Given the same validated issuer/subject, later sign-ins and concurrent initial callbacks resolve to one profile. Changing an email address does not create a second identity. (ID-01, DEC-06, DEC-37.4) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-22 | C | C: First-time admission creates a Portfolio viewer. An administrator grants Contributor access locally. C (AC-01, AC-12, AC-16, DEC-37.4): No automatic team memberships, restricted grants or administrator privilege. (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P" and the marker "P" of the last sentence. |
| AT-23 | C / P | Given a user not assigned access in Okta, they cannot start a new application session. Invalid, expired or mismatched authentication responses do not admit a user. Existing-session revocation is tested separately against the chosen policy. |
| AT-24 | C / P | C (AC-04, OPS-02, DEC-09, DEC-37.4): Given a local membership/grant/role change, the next check uses current permissions. Historical assignments do not restore access. A suspended user cannot use an existing session for protected requests. P (the OPS-02 P sentence in 04-non-functional-and-operations): A suspended user cannot establish a session. Okta sign-in does not reactivate them. (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P" and "A suspended user cannot establish a session or use an existing session for protected requests." |
| AT-38 | C | A Portfolio viewer can read the overview, project details, progress updates and risks/issues. All attempts to create, edit, comment, move, archive or administer business records are denied, including direct requests. |
| AT-39 | C / P | C: Project/team grants do not confer Contributor rights. P: Downgrading to Portfolio viewer removes write access on the next request. The proposed policy applies to ownership transfer and historical references. C (DEC-62.3): The ownership transfer part is C (D-02). The downgrade sentence and the historical references part stay P. (revised 2026-12-29, DEC-62) Superseded by DEC-62.3: the ownership transfer part had the marker "P". |
| AT-41 | C | A Viewer sees correct project task counts without task IDs/details. Project/team boards, task and discussion requests are denied. Restricted projects without a valid grant remain absent from lists, details and aggregates. |
| AT-43 | P | A Portfolio viewer sees correct counts for permitted projects but receives no task IDs/details, team/operational reports or task drill-through. Restricted records and their names/counts/filter options remain absent without a valid project grant. |

### 5.2 Access-control test boundary

A hidden button is insufficient evidence of protection. For denied actors, repeat reads and writes using known record identifiers. Verify there are no restricted names, bodies or counts in responses. Do the tests of administrators' explicitly accepted access separately from the tests of ordinary grant evaluation.

C (POL-02 by DEC-07, DEC-19, AC-27 by DEC-31.4): Under DEC-15 and DEC-19, repeat each denied case as a direct JSON API request and, where relevant, as a direct live-event subscription. Do not rely on the React UI hiding a control. Check response bodies, error messages, filter choices, field definitions, live event payloads and sequence numbers for restricted names, values and counts. (added 2026-12-02, DEC-15, DEC-17, DEC-19) (revised 2026-12-02, R-001: sequence numbers removed. Superseded by DEC-29: the resume-token and replay checks.) Under DEC-29, events carry identifiers only, and there are no resume tokens and no replay. Check that no event carries a field value, and that no event names a task that the recipient is not entitled to read (AC-27 rules 6, 12 and 14). (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

### 5.3 New access tests for custom fields and real-time events

C (DEC-37.4): AT-70–AT-90 are adopted. They are outside the DEC-31.4 named scope (07-decision-register, section 5.10). A test part is C only if its source rule is C. AT-73 and AT-88 are C / P. The other tests in this section are C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "DEC-31.4 does not name them (07-decision-register, section 5.10)." AT-70–AT-90 verify AC-23–AC-27. Of these rules, AC-23–AC-26 are C, and AC-27 is C / P (DEC-31.4, DEC-37.3). Each test must include direct API requests, as in section 5.2. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All tests in this section are P. They verify AC-23–AC-27." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: AT-70–AT-90 stay P." and "A test outside the named scope is C where a selected DEC or a C rule decides it directly (06-delivery-and-acceptance, section 1). The approver decides the adoption of AT-70–AT-90. Until then, they keep their markers." and "Of these rules, AC-23 and AC-26 are C, and AC-24, AC-25 and AC-27 are C / P (DEC-31.4)."

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-70 | C | Given a Contributor, a project owner and a Portfolio viewer, each tries to create, change, retire, restore and promote an organisation custom field. Each also tries to change its "Contributors only" mark. All these attempts are direct API requests. Every request is denied. A service administrator succeeds, and each change appears in the administrator audit. (AC-23) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-71 | C | Given a project, its owner and an administrator can create, change, retire and restore its project custom fields. A non-owner Contributor with project access is denied. A former owner who is now a Portfolio viewer or suspended is denied. (AC-24, AC-04) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-72 | C | Given a restricted project with a project custom field, an ungranted Contributor requests its definitions, filter choices, team board, search and reports directly. No label, help text or option of that field appears. The response for a known field key is the same as for an unknown key. (AC-24) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-73 | C / P | C: Given a visible project task, an unassigned Contributor from another team can edit its organisation and project custom field values. A Portfolio viewer who sends the same edit directly is denied. P: An ungranted Contributor on a restricted project gets the same response as for a missing task. No C rule or selected DEC decides this response for a task read. (AC-25, AC-08) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-74 | C | Given a project and a risk/issue with custom field values, two users try to edit those values. They are a non-owner Contributor and the risk/issue's named responsible person. Both are denied. The project owner and an administrator succeed. (AC-25, AC-10, AC-11) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-75 | C | Given a general task update with two custom field values, the actor can edit one, and the second key belongs to another project. The whole update is rejected. No value changes. The error does not disclose the other project's field. (AC-25) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-76 | C | Given a Portfolio viewer, the viewer reads project detail, risk/issue detail, the project list, a viewer dashboard, a PDF and a CSV. Readable custom field values appear. No "Contributors only" field and no task custom field appears in any of them. The field is not present as an empty value. (AC-25) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-77 | C | Given a Portfolio viewer, the viewer sends a report or list request that filters, sorts or groups by a "Contributors only" field key. The server treats it as an unknown field. The result does not differ in a way that reveals values. (AC-25) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-78 | C | Given a completed CSV and a pending PDF export, an administrator sets the "Contributors only" mark on a field in the export. The disclosure revision increments. Both downloads are refused with an invitation to regenerate. The test is repeated for retire, restore and promotion. It is also repeated for a task archive, a project archive with its effect on child tasks, and a bulk archive. Each case covers a queued, a running and a completed job. No job publishes or serves a file under the old revision. (AC-25, JOB-04) (revised 2026-12-02, R-006) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-79 | C | Given an operational task with organisation custom field values, a Contributor requests the task, its values, its activity and the team CSV directly. This Contributor is not a member of the responsible team. Every request is denied or omits the task. A team member and an administrator can read and edit the values. (AC-25, AC-17) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-80 | C | Given a restricted project task, a user selects an ungranted Contributor in a person field. That person still cannot read the task, gets no notification and does not see the task in My tasks. The candidate list contains no suspended or deactivated users and no hidden project details. (AC-26) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-81 | C | Given a person field value that names a user who is later deactivated, the value stays stored and shows the user as inactive. A new selection of that user is rejected. (AC-26) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-82 | C | Given a task moved from project A to project B under AC-15, a Contributor opens the task, its activity and its API response. This Contributor can read B but not A. No value or label of A's project custom fields appears. An administrator can see them in the full retained audit. (AC-25, AC-22) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-83 | C | Given a Portfolio viewer who knows board, task and project IDs, the viewer subscribes directly to four items. These are a project board, a team board, a task and a readable project page. The board and task subscriptions are denied with the same response as for a missing record. The project page subscription succeeds. (AC-27, AC-02) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-84 | C | Given a team board, the watcher is a team member with no grant to restricted project R. Another user creates, edits, comments on and moves an R task with that team. The watcher receives no event about it, including no column event. After a disconnect and reconnect, the watcher's refetch shows no R task and no change in counts. A granted watcher receives an invalidation event for each change within about 1 second, and the refetch shows the change. No event carries a field value. (AC-27, AC-18) (revised 2026-12-02, R-001) (revised 2026-12-02, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-85 | C | Given a Portfolio viewer on a project page, a non-owner Contributor with task access changes task states. Then the project owner, an enabled Contributor, changes a "Contributors only" organisation custom field value and a readable organisation custom field value on the project. The viewer receives the updated counts and the readable value only. No event carries a task ID, title or the "Contributors only" value. (AC-27, AC-25, D-03.C) (revised 2026-12-02, R-047) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-86 | C | Given an operational task, live events reach only Contributor members of the responsible team and administrators. When the task moves to another team, a former-team member can receive "task left this board". This includes a member whose connection never loaded the card. The event carries no destination team label and no field value. A Contributor who is not entitled to read the task in its old or new team receives no event that names it. (AC-27, AC-17) (revised 2026-12-02, R-002) (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-87 | C | Given a hidden comment and a withdrawn progress update, task and project page watchers receive a placeholder and a removal. No retained text is sent. (AC-27, AC-20) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-88 | C / P | C: Given a user with an open subscription to a restricted project board, the test removes the user's last grant. Then the test repeats with team membership removal, downgrade to Portfolio viewer and suspension. Each time the server closes the subscription. P (the 5-second value in AC-27): The server closes it within 5 seconds after the change commits. C: No event checked under the old authority is handed to the connection after the change commits. The client shows a non-disclosing message. When another valid route remains, the subscription stays open. (AC-27, D-02, AT-15) (revised 2026-12-02, R-003) (revised 2026-12-02, N-001, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P" and "Each time the server closes the subscription within 5 seconds after the change commits." |
| AT-89 | C | Given an open live connection, the session reaches its idle deadline while events and heartbeats continue. The server closes the connection at the deadline. The test is repeated for the absolute deadline, local sign-out and suspension. (AC-27, SES-01, RT-05) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |
| AT-90 | C | Given a client that disconnects, loses access to a project while disconnected, and then reconnects, the server replays no events. The client refetches its open views. Views that it can no longer read get the non-disclosing response, and the client removes their data. No data of that project appears. (AC-27, RT-07, AC-29) (revised 2026-12-02, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P". |

### 5.4 New access tests for the RAG rating and manual card order

C (DEC-31.4): AT-91 is C. C (DEC-61.2): AT-92 is C. Section 2.6, note 12, is the source of its former P part, and note 12 is C. The tests verify section 2.6. Each test must include direct API requests, as in section 5.2. (added 2026-12-02, DEC-22, DEC-23) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All tests in this section are P. They verify section 2.6." (revised 2026-12-29, DEC-61) Superseded by DEC-61: "AT-92 is C / P. Its P part has no C source (section 2.6, note 12)."

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-91 | C | Given a project, a Portfolio viewer and a non-owner Contributor with project access try to set and change its RAG rating. They try through the UI and by direct API request. Every attempt is denied and the rating does not change. The project owner and a service administrator can set and change it. A former owner who is now a Portfolio viewer or suspended is denied. A Portfolio viewer can read the current RAG rating and its reason on project detail, dashboards, reports, PDF and CSV. A user who cannot read a restricted project receives no RAG value or reason for it. (AC-10, AC-02, AC-04, DEC-22) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-92 | C | C: Given a Portfolio viewer who knows task and board IDs, the viewer sends reorder, Move to top/bottom and column-move requests directly. Every request is denied and no order changes. Given a restricted project, a granted Contributor reorders cards on its project board and on a team board. A Contributor without access to the project receives no live event about the reorder. On reload, that Contributor sees no change and no sign of the hidden cards, their positions or their number. C (DEC-61.2): A reorder request that names a hidden neighbour card gets the same response as for a missing card. (AC-08, AC-02, AC-18, AC-27, DEC-23) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-29, DEC-61) Superseded by DEC-61: basis "C / P", and the marker "P" of the hidden neighbour sentence. |

### 5.5 New access tests from the independent review

C (DEC-31.4): The tests in this section are C, except the P parts that 07-decision-register, section 5.10 lists. AT-100, AT-101 and AT-103–AT-108 are C. AT-102 and AT-109–AT-111 are C / P. The tests verify the review changes to AC-08, AC-10, AC-15, AC-16, AC-27, AC-28, AC-29 and D-03. Each test must include direct API requests, as in section 5.2. (added 2026-12-02, R-001–R-036) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All tests in this section are P." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "AT-100, AT-101, AT-103 and AT-104 are C. AT-102, AT-105 and AT-107–AT-111 are C / P. AT-106 stays P (AC-28)."

P: This section defines AT-100–AT-111. AT-112–AT-119 are not defined. A reference to the access tests from the independent review must cite AT-100–AT-111. (added 2026-12-02, N-013, DEC-29)

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-100 | C | Given a team board watcher who cannot read restricted project R, the test runs the same session twice. In the second run, another user makes 50 changes to R tasks with that team. The watcher disconnects and reconnects in both runs. The watcher receives the same frames in both runs, and the refetches after the reconnect return the same data. No frame carries a sequence number, a resume token, a count, a field value or the disclosure revision. (AC-27 rules 6 and 14) (added 2026-12-02, R-001) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-101 | C | Given task T of restricted project A on a team board, four watchers can read T. Watcher 1 loaded T. Watcher 2 has a filter that excludes T. Watcher 3 did not load the page that holds T. Watcher 4 loaded T and then reconnected. A fifth watcher of the same board cannot read A. T moves to a project that none of them can read. Watchers 1–4 can receive "task T left this board", because each is entitled to read T in its old scope. Watcher 4 receives no replay, and its refetch omits T. The fifth watcher receives no event that names T. No event names the destination or carries a field value. (AC-27 rule 12) (added 2026-12-02, R-002) (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-102 | C / P | Given a user with an open subscription to a restricted project board, the test removes the user's last grant at three points. The first is after an event's first access check and before the event is handed to the connection. The second is while events are queued. The third is while the event fan-out is stopped. Each time, every event handed to the connection after the commit is checked against the committed revocation. No event under the old authority is handed over after the commit. Only a frame handed to the network before the commit can arrive later. No grace period based on an observed revision applies. The server closes the subscription or the connection within the closure deadline after the commit (P: 5 seconds). (AC-27 rules 5, 18 and 24) (added 2026-12-02, R-003) (revised 2026-12-02, N-001, R-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "The server closes the subscription or the connection within 5 seconds after the commit." |
| AT-103 | C | Given a project with three RAG changes, a non-owner Contributor, a Portfolio viewer and a former owner request the RAG history. They use direct API reads, project activity, CSV and PDF exports and the refetch after a live event. None receives an earlier RAG entry. Each still reads the current rating where AC-02 or project access allows. The current owner and an administrator read the full history. After an owner transfer, the new owner reads it and the former owner does not. (AC-10 note 6, DEC-27) (added 2026-12-02, R-004) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-104 | C | Given a team board column with readable and hidden cards, a reader watches the column. Another user inserts and reorders hidden cards and moves them to the top and bottom. Rank maintenance then runs. The reader receives no frame, and the reader's refetched order does not change. No response or event contains a rank value. A Move to top by the reader still puts the card first in the whole column, as an administrator sees it. Paging continuation across rank maintenance is an engineering item for the foundation spike (N-006, DEC-29.7). (AC-08 note 13, AC-27) (added 2026-12-02, R-005) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-105 | C | C: Given an operational task of team X, the owner of project P is not a member of X. The owner tries to attach the task to P through the link endpoint and through a general task update. Both requests are denied. An administrator can attach it. C (section 2.1, DEC-37.8): Both denied requests get the same response as for a missing task. In a second case, an owner of both projects moves a task from restricted project A to organisation-visible project B. The confirmation shows the description and comments that become visible to B's readers. (AC-15, AC-17, section 2.1) (added 2026-12-02, R-008) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "Both requests get the same response as for a missing task. An administrator can attach it." (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P" and the marker "P". |
| AT-106 | C | The test uses controlled pauses to run each write against a concurrent revocation in both orders. The writes are a project-link move, a bulk team change of three tasks and an owner-only RAG change. The revocations are a grant removal, a downgrade to Portfolio viewer and an owner transfer. When the revocation commits first, the write is rejected and nothing commits. When the write commits first, it stays and the next request is denied. (AC-28) (added 2026-12-02, R-009) C (AC-28, DEC-37.3, DEC-29.4). (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "P" and "AT-106 stays P (AC-28, a scope-note ID of DEC-31.4). DEC-29.4 decides only the lock order." |
| AT-107 | C | C: A Contributor has two tabs on a team board. The Contributor has a drag in progress on a task of restricted project R and an open editor on another R task. An administrator removes the user's grant to R. The team board stays readable. C (AC-29, DEC-37.3): The user's connections receive a purge control. C: The control names only the affected view and carries no disclosure revision. C (AC-29, DEC-37.3): Both tabs refetch and remove every R card and value from views, caches and stored query data. The drag is cancelled, and the editor shows no R data. Repeat with a Portfolio viewer on a project page when a field becomes "Contributors only". The viewer's connection receives the purge control. A user with no affected view open receives no purge control. (AC-29, AC-27) (added 2026-12-02, R-014) (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "The user's connections receive a purge control that names only the affected view and carries no disclosure revision." (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P" and the two markers "P". |
| AT-108 | C | C: Given user A signed in with two tabs, cached board data and task detail pages in the browser history, A signs out in one tab. Both tabs clear history state, cached pages and stored query data before they render anything. User B then signs in in the same browser. B uses Back and Forward and opens a restored or suspended tab. No data from A appears in any view, browser storage or cache, even briefly. No URL or history entry holds a name, title or field value. Authenticated responses carry `Cache-Control: no-store`. Repeat with an account switch instead of sign-out. C (AC-29, DEC-37.3): Repeat with session expiry instead of sign-out. (AC-29) (added 2026-12-02, R-014) (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "Repeat with session expiry and with an account switch instead of sign-out." (revised 2026-12-06, DEC-37) Superseded by DEC-37: basis "C / P" and the marker "P". |
| AT-109 | C / P | P: Given a Portfolio viewer, the portfolio dashboard and reports offer no team filter. A direct request with a team filter gets the same response as a request with an unknown parameter. C (AC-02, D-03.C): No response shows whether a team has work in a project. (D-03.C, DB-06) (added 2026-12-02, R-031) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-110 | C / P | C: Given a new installation with no administrator, the first person who signs in becomes a Portfolio viewer only. The operator runs the bootstrap command with a person's issuer and subject. That person becomes an administrator, and the audit records the run. A rerun creates no second profile and changes no other user. P: A command with an issuer other than the configured Okta issuer is rejected. (Section 2.7, AC-01, AT-22) (added 2026-12-02, R-036) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-111 | C / P | C: Given administrators A and B, A suspends B at once, without any transfer step. C (DEC-41.2): A then tries to downgrade their own role. The service refuses with `409 last_administrator`. C: A new first sign-in still creates only a Portfolio viewer. P: The operator command refuses B's suspended profile. C: It restores administrator access for another named person. The administrator audit records the command run. P: The administrator audit also records the suspension. (Section 2.7, AC-16) (added 2026-12-02, R-036) (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P" and "Each step is in the administrator audit." (revised 2026-12-07, DEC-41) Superseded by DEC-41: "P: A then downgrades their own role after a warning, so no enabled administrator remains." (revised 2026-12-20, DEC-50.5) Superseded by DEC-50.5: "P: The administrator audit also records the suspension and the downgrade." |

## 6 Open items and points for review

These items need a decision or a reply from another document owner. They are recorded here so that the trail is visible. The coordinator records them in 07-decision-register.

| Item | Detail |
|---|---|
| OI-05 | Approval of AC-23–AC-27 and AT-70–AT-90 is part of open item OI-05 (approve CF-04–CF-14, RCF-01–RCF-06, RT-02–RT-07 and AC-27). OI-05 now also covers the section 2.6 notes and AT-91–AT-92 (revised 2026-12-02, DEC-22, DEC-23). OI-05 also covers AC-28, AC-29, the section 2.7 note and AT-100–AT-111 (revised 2026-12-02, R-009, R-014, R-036). Closed 2026-12-02: DEC-31.4 closes OI-05 (07-decision-register, section 5.10). Its named scope covers AC-23–AC-27 and, in this document, AT-91, AT-92 and AT-100–AT-111. AC-28 and AC-29 are scope-note IDs. Their P parts stay P until the approver confirms the scope. DEC-31.4 does not name AT-70–AT-90, the section 2.6 notes or the section 2.7 note. AT-70–AT-90 stay P. The notes are C where a selected DEC or a C rule decides them. (revised 2026-12-04, DEC-31) Update 2026-12-06: DEC-37.3 confirms the scope, so the P parts of AC-28 and AC-29 are C. DEC-37.4 adopts AT-70–AT-90. A test part is C only if its source rule is C. (revised 2026-12-06, DEC-37) Update 2026-12-29: DEC-61.1 and DEC-61.2 approve notes 8 and 12 of section 2.6. Every section 2.6 note is C, and AT-92 is C. OI-05 stays closed. (revised 2026-12-29, DEC-61) |
| "Project fields" wording | AC-10 (C) uses "project fields" for built-in project information. DEC-16 uses "project fields" for the project custom field tier. Section 2.3 separates the meanings. The glossary in 00-overview must use the same split. Update 2026-12-02: the set now uses "standard project fields" and "project custom field" (Brief addendum 2). |
| Catalogue range in section 4 | The C statement "AC-01–AC-16 are the sole permission catalogue" is kept unchanged. The catalogue now holds proposed rows up to AC-29. A P note explains this. The decision owner can confirm whether the C wording needs a formal amendment. Update 2026-12-04: AC-17, AC-18, AC-20–AC-23 and AC-26 are C. AC-04, AC-19, AC-24, AC-25, AC-27 and AC-29 are C / P. AC-28 is P. The point for the decision owner does not change. (revised 2026-12-04, DEC-31) Update 2026-12-06: AC-19, AC-24, AC-25, AC-28 and AC-29 are C (DEC-37.3). AC-04 and AC-27 are C / P. The point for the decision owner does not change. (revised 2026-12-06, DEC-37) |
| "Contributors only" attribute | CF-04 does not list a "Contributors only" attribute in the field definition. 01-work-management must add it, or AC-25 must be the only place that defines it. Closed 2026-12-02: 01-work-management section 7.2 now lists the attribute (R-053). |
| Project custom fields on closed projects | AC-24 rule 9 blocks definition changes on archived projects. LIF-01 allows owner/administrator "project fields" changes on Completed and Cancelled projects. It is not decided whether the same exception applies to project custom field definitions. Update 2026-12-02: the action-by-state matrix LIF-03 in 01-work-management must decide it. AC-24 rule 9 refers to LIF-03 (R-026, R-053). Update 2026-12-04: the archived-project part of AC-24 rule 9 is C (LIF-02, DEC-04). LIF-03 is a scope-note ID of DEC-31.4. The Completed and Cancelled part stays P until the approver confirms the scope. (revised 2026-12-04, DEC-31) Update 2026-12-06: LIF-03 is C (DEC-37.3). LIF-03 decides the Completed and Cancelled part of AC-24 rule 9. (revised 2026-12-06, DEC-37) |
| Project-link move and custom values | CF-xx does not say what happens to source-project custom field values after a project-link move. AC-25 rule 23 only defines who can read them. 01-work-management must define storage. Closed 2026-12-02: DEC-28 decides. CF-17 removes the values from the task. AC-25 rule 23 refers to it (R-007, R-053). |
| OPT-01 and custom fields | If DEC-12 adopts OPT-01, it is not decided whether the responsible person can edit risk/issue custom field values. AC-25 assumes no. Closed 2026-12-02: DEC-31.1 does not adopt OPT-01 (DEC-12). Only the project owner and service administrators can edit risk/issue custom field values (AC-25 rule 13). (revised 2026-12-04, DEC-31) |
| Live-event sequence numbers | The architecture uses one sequence number per board. Per-recipient filtering creates gaps that can disclose hidden activity and trigger needless replay. AC-27 rule 14 requires a non-disclosing scheme. ARCHITECTURE.md must define it. Closed 2026-12-02: AC-27 rule 14 now requires opaque resume tokens and no sequence numbers to clients. ARCHITECTURE.md must implement this (R-001). Update 2026-12-02: DEC-29 replaces this with invalidation-only events. There are no resume tokens and no replay (AC-27 rules 6, 14 and 15). |
| Architecture conflict policy | ARCHITECTURE.md v0.2 uses last write wins per field. CON-01 and D-05 require optimistic revision checks. This affects access only indirectly, but the architecture must reconcile it. Closed 2026-12-02: ARCHITECTURE.md withdraws per-field last write wins for CON-01 revisions (R-053). |
| Suspension closure time | AC-27 requires suspension to close connections. No closure time is set. It must use the revocation window that OPS-02 and DEC-09 will set. Closed 2026-12-02: AC-27 rule 18 sets a closure deadline of 5 seconds after the access change commits (R-003). |
| RAG history for viewers | DEC-22 lets viewers read the RAG rating and its reason. It does not say whether viewers can read earlier RAG entries in project history, or who set the rating. Section 2.6 assumes the current entry only. 01-work-management and 02-reporting must confirm. The CSV column `rag_set_by` appears in viewer exports under 02-reporting. Closed 2026-12-02: DEC-27 decides. Viewers read the current entry and who set it. RAG history is for the owner and administrators (AC-10 note 6, R-004). |
| Return to Not rated | PR-02 lists Not rated as a value. It is not stated whether an owner can set a rated project back to Not rated. This affects AC-10 only as an action to allow or deny. Closed 2026-12-02: DEC-27 allows a return to Not rated, with a reason. AC-10 notes 2–4 govern who can do it (R-053). |
| Hidden cards and column order | KX-10 "Move to top/bottom" works on the whole column, and team board columns can hold restricted-project tasks that the actor cannot read. Section 2.6 rule 13 requires non-disclosure. ARCHITECTURE.md must confirm that server-computed ranks do not leak through responses or events. Closed 2026-12-02: AC-08 note 13 now forbids rank values in responses and events (R-005). |
| Engineering items (DEC-29.7) | External document review is closed. N-004 (live connection bounds), N-006 (paging across rank maintenance) and N-009 (replay retention) are tracked as engineering items for the foundation spike and acceptance tests in ARCHITECTURE.md. They are not re-specified here. N-009 no longer applies to this document, because there is no replay. |
| OI-09 | Closed by DEC-30.1 (2026-12-02), recorded in 07-decision-register. Do the High findings of the independent review (R-001–R-015 and N-001, N-002, N-005, N-007, N-008, N-017) join GATE-I2 alongside the ten original High findings? Several of them concern this document. Recommended: yes. Each is closed by its document fix plus the matching foundation evidence. Closed 2026-12-02: DEC-30.1 decides yes. These findings join GATE-I2 (06-delivery-and-acceptance). Superseded by DEC-30: "Open, recorded in 07-decision-register." (revised 2026-12-02, DEC-30) |

## 7 Changes from specification v1.11

### 7.1 Content moved here

| Content in this document | Source in specification v1.11 |
|---|---|
| Section 2 catalogue AC-01–AC-22 and its introduction | §4 Canonical permission catalogue |
| Section 2.1 How to apply the project-link exception | §4 sub-section |
| Section 2.2 Consequences of the accepted model | §4 sub-section |
| Section 3 VS-01, VS-02, D-02 and its P paragraphs, D-03.C, D-03.P | §5 Visibility, shared records and archives (D-01, D-04 and D-05 moved to 01-work-management) |
| Section 4 Audience and role decisions | §19 Audience and role decisions |
| Section 5.1 AT-14–AT-24 and introduction | §11 Acceptance criteria: access and identity |
| Section 5.1 AT-38, AT-39, AT-41 | §19 Additional acceptance scenarios |
| Section 5.1 AT-43 | §25 Additional acceptance scenarios |
| Section 5.2 Access-control test boundary | §11 sub-section |

Editorial changes without a change of meaning: Word escapes and bold headings removed. The AC table now has separate ID, Basis and Policy columns. "Section N" references are replaced with document and ID references.

There were no "HTMX fragment" references in the moved content. The equivalent statement for DEC-15 is the added P paragraph in section 2.2. POL-01 itself lives in ARCHITECTURE.md.

### 7.2 Revised and added requirements

| ID or text | Change | Decision |
|---|---|---|
| AC-23 | Added (P): organisation custom field definitions | DEC-16 |
| AC-24 | Added (P): project custom field definitions | DEC-16 |
| AC-25 | Added (P): reading and editing custom field values, viewer and "Contributors only" rules, disclosure revision | DEC-16 |
| AC-26 | Added (P): person custom fields never grant access | DEC-16 |
| AC-27 | Added (P): real-time event authorisation | DEC-17 |
| Section 2 introduction | Added P note for AC-23–AC-27 | DEC-16, DEC-17 |
| Section 2.2 | Added P paragraphs: API and live events use the policy boundary. Future external access only narrows permissions | DEC-15, DEC-17, DEC-19 |
| Section 2.3 | Added terminology note for "project fields" | DEC-16 |
| Sections 2.4, 2.5 | Added P detail for AC-23–AC-27 | DEC-16, DEC-17 |
| VS-02 | C text unchanged. Added P note that defines a direct request for the API and live connection | DEC-17, DEC-19 |
| D-02 first P paragraph | Revised: custom field values and live events also pass through POL-01 | DEC-16, DEC-17 |
| D-02 second P paragraph | Revised: open live subscriptions are re-checked and closed under AC-27 | DEC-17 |
| Section 4 | C text unchanged. Added P note that AC-17–AC-27 extend the catalogue | DEC-16, DEC-17 |
| Section 5.2 | Added P paragraph: test through the JSON API and live connection | DEC-15, DEC-17, DEC-19 |
| AT-70–AT-90 | Added (P): access tests for AC-23–AC-27 | DEC-16, DEC-17 |
| Version 0.2 | Header and section 1 updated for DEC-20–DEC-26. Closed open items noted | DEC-20–DEC-26 |
| Section 2 | Added P pointer to the section 2.6 notes | DEC-22, DEC-23, DEC-24 |
| Section 2.3 | Added P note: "standard project fields" and "project custom field" terminology | Brief addendum 2 |
| Section 2.6 (AC-10 note) | Added (P): the manual RAG rating is a standard project field under AC-10. Viewers can read it with its reason | DEC-22 |
| Section 2.6 (AC-08 note) | Added (P): manual reorder is a card move under AC-08. Board Sort by needs only read access | DEC-23, DEC-24 |
| AT-91–AT-92 | Added (P): access tests for RAG and manual card order | DEC-22, DEC-23 |
| Section 6 | OI-05 row extended. Terminology row updated. Added review points: RAG history for viewers, return to Not rated, hidden cards and column order | DEC-22, DEC-23 |

### 7.3 Changes in version 0.3 (2026-12-02, independent review)

| ID or text | Change | Finding or decision |
|---|---|---|
| Version 0.3 | Header, section 1 list and status note updated | DEC-28, review |
| AC-27 row, section 2.5 rules 5, 18 | Revised (P): access check at release to the connection, closure within 5 seconds, fail closed when access cannot be confirmed | R-003 |
| Section 2.5 rule 12 | Revised (P): a removal event names a task only for a connection that already received it | R-002 |
| Section 2.5 rule 14 | Revised (P): no sequence numbers to clients, opaque resume tokens | R-001 |
| Section 2.5 rule 19 | Revised (P): client purge under AC-29 | R-014 |
| AC-28 and section 2.8 | Added (P): write authority checked inside the write transaction and ordered against concurrent policy changes | R-009 |
| AC-29 and section 2.9 | Added (P): client purge on partial access loss, sign-out or account switch | R-014 |
| Section 2 introduction | Added P notes for AC-28, AC-29 and the section 2.7 note | R-009, R-014, R-036 |
| Section 2.1 | Added P notes: the actor must read the task for any project-link change. A move that widens the audience shows what becomes visible | R-008 |
| AC-24 rule 9 | Revised (P): LIF-03 applies to Completed and Cancelled projects | R-026, R-053 |
| AC-25 rules 20, 21 | Revised (P): archive and parent effects and bulk changes increment the disclosure revision. No queued, running or completed job delivers under the old revision | R-006 |
| AC-25 rule 23 | Revised (P): source-project values are removed on a move (CF-17). Only the administrator audit keeps them | R-007, R-053, DEC-28 |
| Section 2.6 note 6 | Revised (P): RAG history audience is the current owner and administrators, on every output | R-004 |
| Section 2.6 note 9 | Revised (P): pointer to LIF-03 | R-026 |
| Section 2.6 note 13 | Revised (P): no rank values in responses or events. Hidden changes cause no observable change | R-005 |
| Section 2.7 | Added (P): AC-16 note on operator bootstrap and last-administrator recovery | R-036 |
| D-03 | Added P note: no portfolio team filter for viewers | R-031 |
| Section 4 | P note now covers AC-17–AC-29 | R-009, R-014 |
| Section 5.2 | Revised P paragraph: check resume tokens and replay instead of sequence numbers | R-001 |
| AT-78, AT-84, AT-86, AT-88 | Revised (P) for the changes above | R-006, R-001, R-002, R-003 |
| AT-85 | Revised (P): named actors (project owner for project values) | R-047 |
| AT-100–AT-111 | Added (P): access tests for the review changes | R-001–R-036 |
| Section 6 | Closed stale or resolved rows. Updated OI-05 and the closed-project row | R-001, R-003, R-004, R-005, R-007, R-053 |

### 7.4 Changes in version 0.4 (2026-12-02, re-check, DEC-29)

| ID or text | Change | Finding or decision |
|---|---|---|
| Version 0.4 | Header and section 1 status note updated | DEC-29 |
| AC-19 | Revised (P): LIF-03 is the canonical source for lifecycle actions, including the administrator hide-comment action | N-014 |
| AC-25 rule 20 | Revised (P): complete and authoritative list of disclosure revision triggers | R-006 |
| AC-25 rule 21 | Revised (P): the actor check at publication and download covers enabled state, role and current read scope | R-006 |
| AC-26 row, rules 8, 9 | Added (P): person-picker authority. Any Contributor/administrator who can edit the record. Name and team only | R-030 |
| AC-27 row, section 2.5 introduction | Revised (P): invalidation-only events with entitlement-based naming. Check against committed access before hand-off. Accepted in-flight boundary. No replay | DEC-29.1, DEC-29.3, N-001, R-003 |
| Section 2.5 rules 5, 6, 9–16, 18, 24 | Revised (P) for the invalidation model and the check before hand-off. Observed-revision grace period removed. Global access signals stay in the server | DEC-29.1, DEC-29.3, N-001, N-003 |
| Section 2.6 note 6 | Revised (P): "live-event replay" becomes "live-event refetches" | DEC-29 |
| AC-29 row, section 2.9 rules 2, 4, 7 | Revised (P): purge controls only for affected authorised views, also for Viewers. History state, cached pages and stored query data cleared before render | N-003, N-017, DEC-29.5 |
| Section 2.9 rules 10, 11 | Added (P): IDs only in URLs and history state. `Cache-Control: no-store`. No cached content on Back, Forward or restored tabs | N-017, DEC-29.5 |
| Section 5.2 | Revised P paragraph: check for field values and entitlement-based naming instead of resume tokens | N-003, DEC-29 |
| Section 5.5 introduction | Added P note: the section defines AT-100–AT-111 only | N-013 |
| AT-84, AT-86, AT-90, AT-100, AT-101, AT-102, AT-104, AT-107, AT-108 | Revised (P) for the invalidation model, the check before hand-off, purge controls and browser state | DEC-29, N-001, N-003, N-017, R-003 |
| AT-88, AT-103 | Revised (P): wording for hand-off and refetch | N-001, DEC-29 |
| Section 6 | Live-event sequence number row updated. Added rows for the DEC-29.7 engineering items and OI-09 | DEC-29.7, OI-09 |

### 7.5 STE-based (advisory) language pass, 2026-12-02

This pass changes the form of the text only. It does not change scope, conditions, numbers, actors, exceptions, IDs, status markers or revision markers. The result is STE-based (advisory) text. It is not STE-compliant (ASD-STE100 Issue 9).

Level and mode:

- Level: advisory. Dictionary findings are suggestions only. Weak modals and part-of-speech or meaning traps are mandatory.
- Mode: descriptive (25 words at most for each sentence). The test action lines were judged by hand as procedural text.

Checker results (`ste_check.py --mode descriptive`, with the shared `--tn` list):

| Count | Before | After |
|---|---|---|
| Errors | 74 | 2 |
| Review findings | 193 | 172 |

The two errors that stay are deliberate:

- Section 4 C: "200–300 may read the portfolio". The meaning of "may" is not clear (permission or estimate). Thus the source modal stays. The decision owner must make a decision.
- AC-17: "must be enabled eligible members". This is a false finding: "enabled" is an adjective here.

Most review findings that stay are of two types. The first type is a descriptive passive where the actor is not known or not important (rule 3.6). The second type is an "-ing" noun in a list item or label (rule 3.5). We accepted them.

Kept technical words (TN/TV):

- All terms in the shared `--tn` list.
- "check" and "re-check" as technical verbs for an authorisation check.
- "see" for what a user sees on the screen.
- "get" in the sense "receive" ("get the same response").
- "help text" as a field label.
- Document labels: "Reading:", "Editing:", "Disclosure revision:", "Activity:", "Subscriptions:".

Deliberate deviations:

- British spelling (organisation, authorisation, behaviour) stays. This is the house style of the organisation.
- The section 5.2 P paragraph keeps more than 6 sentences. Each revision marker is at its own place. If we divide the paragraph, the second part has no P marker.
- Revision markers "(revised …)" and "(added …)" are metadata. They are not counted as sentences.
- Imperatives in some C and P rows ("Apply …", "Deny …", "Preserve …") stay. If we add an actor, the requirement form changes.
- AC-09 "while retaining records" stays in the C text.
- Terminology: "admin" became "administrator", "logout" became "sign-out", and "contributor" became "Contributor" in all text outside IDs and code.
- Where the source used "must be denied/rejected/refused/ordered/checked", the new text names "the server" as the actor. This agrees with section 2.2 (the server is the enforcement boundary). The decision owner must make sure that this is correct.

Modal mapping:

- "may" (permission) became "can" in AC-05, AC-06, AC-08, AC-09, AC-13, AC-14, AC-18, AC-20, AC-21, AC-22 and D-03.C.
- AC-21 "No recipient may read another person's inbox" became "No recipient can read another person's inbox". This is a prohibition, written in the same form as the "Only … can" rows.
- AC-25 rule 7 "could infer" became "can possibly infer".
- AC-25 rule 10 "would disclose" became "discloses". D-03 P note "The filter would show" became "A team filter shows".
- Modals that we could not map with certainty: section 4 C "200–300 may read the portfolio" (kept). AC-25 row "A custom field value follows its record" (kept, because "follows" possibly means "has the same access rules as").

Changed C statements (the approver must check each one):

| ID | Before | After |
|---|---|---|
| Section 2 introduction | This is the canonical policy source; other sections describe workflows and refer here. | This is the canonical policy source. Other sections describe workflows and refer here. |
| AC-05 | Any Contributor/admin may create a project; the creator is its initial accountable owner. | Any Contributor/administrator can create a project. The creator is its initial accountable owner. |
| AC-06 | A Contributor/admin who can view the project may create a task in it. | A Contributor/administrator who can view the project can create a task in it. |
| AC-07 | Contributor/admin is the required role; one responsible team is required. | Contributor/administrator is the required role. One responsible team is required. |
| AC-08 | Any Contributor/admin who can view the task may edit it or change workflow state, regardless of assignment or team. The project-link exception in AC-15 overrides ordinary task editing; proposed lifecycle and operational transfer rules also need approval. | Any Contributor/administrator who can view the task can edit it or change workflow state, regardless of assignment or team. The project-link exception in AC-15 overrides ordinary task editing. Proposed lifecycle and operational transfer rules also need approval. |
| AC-09 | Contributors/admins with task access may add comments. An author with that role and access may edit their own comments. Administrators may hide comments while retaining records. | Contributors/administrators with task access can add comments. An author with that role and access can edit their own comments. Administrators can hide comments while retaining records. |
| AC-13 | The project owner and service administrators may archive or restore the project. | The project owner and service administrators can archive or restore the project. |
| AC-14 | A Contributor/admin with task access may archive or restore the task. | A Contributor/administrator with task access can archive or restore the task. |
| AC-15 | Operational to project: target owner or admin. Project to operational: source owner or admin. Project A to B: owner of both projects or admin. | Operational to project: target owner or administrator. Project to operational: source owner or administrator. Project A to B: owner of both projects or administrator. |
| AC-16 | Administrators have global project management authority; automatic Okta group-to-team synchronisation is not selected. | Administrators have global project management authority. Automatic Okta group-to-team synchronisation is not selected. |
| VS-01 | Apply the default/restricted project visibility in AC-03; project grants can name people, teams or both. | Apply the default/restricted project visibility in AC-03. Project grants can name people, teams or both. |
| D-03.C | Portfolio viewers may see project task counts without task access. | Portfolio viewers can see project task counts without task access. |
| Section 4 (AC-01 admission) | Viewer-first admission and local Contributor promotion follow AC-01. | AC-01 applies to Viewer-first admission and local Contributor promotion. |
| AT-17 | A contributor who does not own every affected project cannot change a task's project. Target owner can attach; source owner can detach; A → B requires both ownerships or admin. | A Contributor who does not own every affected project cannot change a task's project. Target owner can attach. Source owner can detach. A → B requires both ownerships or administrator. |
| AT-20 | Given a user assigned to the application in Okta, their first successful sign-in creates a service profile and admits them without a local invitation or manual admission approval. | Given a user assigned to the application in Okta, their first successful sign-in creates a service profile and admits them. No local invitation or manual admission approval is required. |
| AT-22 (C part) | First-time admission creates a Portfolio viewer; an administrator grants Contributor access locally. | First-time admission creates a Portfolio viewer. An administrator grants Contributor access locally. |

Other changes: section 2.1 heading "Applying the project-link exception" became "How to apply the project-link exception" (the number stays, and the section 7.1 row agrees). The section 1 list item for the catalogue is now a nested list. There are no quoted "Superseded by" texts in this document.

### 7.6 Changes in version 0.5 (2026-12-02, DEC-30)

| ID or text | Change | Finding or decision |
|---|---|---|
| Version 0.5 | Header and section 1 decision range updated | DEC-30 |
| Section 6, OI-09 row | Closed by DEC-30.1. The findings join GATE-I2. Original text kept | DEC-30.1 |
| Header, sections 1–6 | DEC-31 marker part 4 of 7. Decision range DEC-15–DEC-31, version unchanged. P to C where a selected DEC or a C rule decides the item: DEC-01–DEC-07, DEC-09, DEC-10, DEC-14, DEC-29.5 and DEC-31.4 (AC-23–AC-27, AT-91, AT-92, AT-100–AT-111). Mixed items split into C and P parts. Parts that wait for LIF-03, D-06, AC-28 or AC-29 stay P. AT-70–AT-90 stay P. Old markers and words kept in "Superseded by DEC-31" notes | DEC-31.1, DEC-31.2, DEC-31.4 |
| Section 5.3 | DEC-31 consistency pass, after parts 1–7. The reason for AT-70–AT-90 uses the 06-delivery-and-acceptance wording for tests outside the DEC-31.4 named scope. Their adoption stays open for the approver. The markers do not change. Old words kept in a "Superseded by DEC-31" note | DEC-31.4 |
| Header, section 1, AC-02, AC-03, AC-04 | DEC-32 (2026-12-04). Decision range DEC-15–DEC-32, version unchanged. AC-02 gets a C sentence: a Portfolio viewer can list and read the teams that are not retired, with the name and status only (DEC-32.2). AC-03 and AC-04 get a C sentence: a retired team gives no access through grants or memberships (DEC-32.1). No other marker changes. No test contradicts DEC-32. Old words kept in a "Superseded by DEC-32" note | DEC-32.1, DEC-32.2 |
| Header, section 1, AC-25 rule 20, AC-27 rule 17 | DEC-33 (2026-12-04). Decision range DEC-15–DEC-33, version unchanged. AC-25 rule 20 lists team retirement as a disclosure revision trigger (C, DEC-33). AC-27 rule 17 lists team retirement as an event that starts the re-check of open subscriptions (C, DEC-33). No other marker changes. AT-88 does not test team retirement. AT-88 does not change (refer to 07-decision-register, section 5.12). Old words kept in a "Superseded by DEC-33" note | DEC-33 |
| Sections 1, 2, 2.1, 2.4–2.6, 2.8, 2.9, 4, 5.1, 5.3, 5.5 and 6 | DEC-37 (2026-12-06). Section 1: a DEC-37 note. Section 2.1: the P rules are C (DEC-37.8). AC-19, AC-24, AC-25, AC-28, AC-29, sections 2.8 and 2.9, and the LIF-03, D-06 and AC-29 parts of sections 2.4–2.6 are C (DEC-37.3). AT-16, AT-21, AT-22, AT-24 and AT-70–AT-90 are adopted (DEC-37.4). AT-73 and AT-88 are C / P, and AT-24 is C / P. AT-18 and AT-105–AT-108 are C. The 5-second value in AC-27 and the other parts with a P source stay P. The DEC-31 status notes in sections 1, 2.4 and 2.5 record the outcome. Section 6: updates to three rows. Old text kept in "Superseded by DEC-37" notes | DEC-37.3, DEC-37.4, DEC-37.8 |
| Section 2.7 and AT-111 | DEC-41 (2026-12-07). Section 2.7: the downgrade parts of rule 9 are C (DEC-41.2). The service refuses the downgrade of the last enabled administrator (`409 last_administrator`). The P proposal to allow it after a UI warning is not adopted. The introduction of section 2.7 no longer lists these parts as P. The suspension part of rule 9 and rule 10 do not change. AT-111: the downgrade step is C (DEC-41.2), and the service refuses the downgrade. The other P parts of AT-111 stay P. Header unchanged. Old text kept in "Superseded by DEC-41" notes | DEC-41.2 |
| AT-111 | DEC-50 (2026-12-20), applied by packet 074. AT-111: the P sentence on the administrator audit names the suspension only (DEC-50.5). The refused downgrade writes no audit row (DEC-41.2). The sentence stays P. AT-111.8 of the Increment 2 catalogue is not a case. Header unchanged. Old text kept in a "Superseded by DEC-50.5" note | DEC-50.5 |
| Sections 2.6, 5.4 and 6 | DEC-61 (2026-12-29). Section 2.6: notes 8 and 12 are C (DEC-61.1, DEC-61.2). The note text does not change. The section introduction no longer names P notes. Section 5.4: AT-92 is C (DEC-61.2). The test text does not change. Section 6: the OI-05 row gets a dated update. Header and section 1 unchanged. Old text kept in "Superseded by DEC-61" notes | DEC-61 |
| Header, sections 1, 2, 3 and 5.1 | DEC-62 (2026-12-29). Header and section 1: the decision range is DEC-15–DEC-62 and DEC-01–DEC-62. DEC-34–DEC-61 did not update these ranges. AC-12: a C (DEC-62.4) sentence places the visibility change under project access management. D-02: the owner transfer sentences are C (DEC-62.3), with no automatic grant for the previous owner. AT-19 is C (DEC-62.3). AT-39: the ownership transfer part is C. Its text does not change. Version unchanged. Old text kept in "Superseded by DEC-62" and "Superseded by DEC-62.3" notes | DEC-62 |
