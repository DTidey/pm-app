# Decision Register

| | |
|---|---|
| **Document** | 07-decision-register.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.6 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service product owner |

## 1 How to use this register

This register holds:

- the decision table
- the High findings that the Increment 2 gate checks
- the decisions DEC-01–DEC-31 (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31)
- the accepted risks
- the open items
- the deployment responsibilities
- the review finding dispositions
- the record of the review re-check
- the revision ledger.

The gate itself (GATE-I2) is in 06-delivery-and-acceptance. (revised 2026-12-02, R-053, DEC-28) (revised 2026-12-02, DEC-29)

The status markers C, P and O are defined in 00-overview, section 4.

No approval in this register is inferred. The requester selected DEC-15–DEC-31 on 2026-12-02. By DEC-31.1, the requester also selected DEC-01–DEC-14 on 2026-12-02. The approver name for DEC-01–DEC-31 is to record. (revised 2026-12-02, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31)

> Superseded by DEC-31: "DEC-01–DEC-14 still wait for a decision. The requester selected DEC-15–DEC-30 on 2026-12-02. The approver name for DEC-15–DEC-30 is to record."

## 2 Decisions and technical acceptance checks (v1.11 section 18)

Version 1.11 preserves the confirmed business, reporting and recovery decisions. The 44-finding review adds corrections and proposals linked to decision IDs. 06-delivery-and-acceptance records the Increment 2 gate. Section 3 of this document records the High findings that the gate checks. New policies are not approved only because the review identified a gap.

| Decision | Agreed decision and remaining input |
| :---- | :---- |
| Maintainer and stack | C: FastAPI + React, with Python, Tailwind CSS, PostgreSQL and Docker Compose on Linux. One application with shared business rules. The development team builds with AI tools and owns the whole service. P: Versions and the development handover practices (refer to 06-delivery-and-acceptance, DEV-01–DEV-04). (revised 2026-12-02, DEC-15) |
| Hosting and access | C: Docker Compose on Linux. Access only through the organisational network/VPN. P: One VM. O: Development team confirms distribution, resources, DNS/HTTPS, network rules, registry and operator access. |
| Identity operations | P: Proposed org issuer, Web Application, 30-minute idle/eight-hour maximum and coordinated suspension. O: Identity owner confirms settings, session policy, accountable operator and revocation window. DEC-06/DEC-09 separate these decisions. |
| Scale and recovery | C: 50 contributors, 200–300 readers. 20–30 active users combined. RPO 24 elapsed hours. RTO four business hours under the support calendar (refer to 04-non-functional-and-operations, Operating targets and recovery). O: Annual excluded dates and clock rules. P: Workload tests and 99.5% availability. |
| Product and information policy | C: Viewer scope and local Contributor assignment (refer to 03-access-control, Audience and role decisions). P: Design, WCAG 2.2 AA, browsers, timezone and field limits. O: Branding, device fleet and retention. |

> **Superseded by DEC-15.** The "Maintainer and stack" row read: "C: Python/Django, templates/HTMX, Tailwind, PostgreSQL, Gunicorn and Docker Compose. The development team builds with AI tools and owns the whole service. P: Versions and section 19 handover practices."

P: DEC-01–DEC-14 separate business defaults, technical designs and optional amendments. Before an increment, record each prerequisite's selected option, approver, date and rationale. The confirmed one-team invariant is not an open choice, but its creation UX/default is an open choice. Do not implement unresolved P/O behaviour as if agreed.

The acceptance scenarios AT-31–AT-37 from v1.11 section 18 are in 06-delivery-and-acceptance.

## 3 Increment 2 gate and High findings (v1.11 section 37)

GATE-I2, GATE-I2.P and the export approval paragraph are defined in 06-delivery-and-acceptance (canonical). This register holds the High findings that the gate checks. The new proposals have no recorded approval yet. Application checks are planned. They are not run yet.

| High finding | Required disposition / evidence |
| :---- | :---- |
| GI-01 | Service product owner. Selected operational-task and team-board visibility matrix, including assignment/transfer implications. |
| GI-02 | Service product owner and information owner. Selected correction/withdrawal policy, audit audience and freshness semantics. Read/export suppression cases defined. |
| SU-01 | Service product owner. Approved title/ID search scope, eligible record types and actor-scoped results/counts. Implementation increment assigned. |
| SU-02 | Service product owner. Approved fixed My tasks scope/defaults and access behaviour. It is not a saved personal view. |
| SU-03 | Service product owner. Approved notification channel, event/recipient rules, visibility rules and implementation increment. |
| TS-01 | Development technical lead with identity owner. Identity design forbids email matching. Foundation tests cover issuer/subject identity, email change/reuse and concurrent admission. |
| TS-02 | Development technical lead. Approved execution topology, limit strategy and failure contract, with representative feasibility evidence. Approve numeric resource limits before Increment 6. Full report templates and capacity/recovery checks follow in that increment. |
| TS-03 | Development technical lead. Canonical policy module/selector contract, entry-point inventory and passing foundation deny/non-disclosure cases. |
| DR-01 | Service product owner and development technical lead. Accepted Increment 2 default register, with IDs, authority, rationale and decision dates. |
| DR-02 | Development technical lead. Clean-checkout local sign-in demonstration and production refusal of development identity configuration. Real-Okta release test planned. |

Note (2026-12-02): DEC-15 changes the stack. The TS-01, TS-03 and DR-02 evidence must come from the FastAPI + React stack. The engineering contracts (ID-01, POL-01–POL-03, LOCAL-01, LOCAL-02) are in ARCHITECTURE.md.

Note (2026-12-02): The independent review and its re-check raised more High findings (R-001–R-015 and N-001, N-002, N-005, N-007, N-008, N-017). This table does not list them. By DEC-30.1 (section 5.9), they join GATE-I2, alongside the ten original High findings in this table. Each of them closes with its document fix and the matching foundation evidence (a test result or spike evidence). OI-09 is closed. (added 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "Open item OI-09 asks whether they join GATE-I2."

## 4 Decision register DEC-01–DEC-14 (v1.11 section 37)

C: DEC-31.1 selected each DEC entry on 2026-12-02. (revised 2026-12-02, DEC-31) Superseded by DEC-31: "P: Each DEC entry waits for a decision."

P: The build pack records affected IDs, recommendation, authority, due gate, approval person/date, selected option and rationale as separate fields. Empty approval fields are intentional. No approval is inferred.

Status of every entry in this table: Selected (C) by DEC-31.1 (2026-12-02). The selected option is in the "Status" column. Approver: to record. (revised 2026-12-02, DEC-31)

> Superseded by DEC-31: "Status of every entry in this table on 2026-12-02: awaiting decision. Approver, date and selected option: to record."

| Decision / owner | Recommended choice and due gate | Where the affected IDs live | Status (DEC-31.1) |
| :---- | :---- | :---- | :---- |
| **DEC-01** · Operational visibility and team entry<br>Service product owner | Adopt AC-17/AC-18: team-member Contributors and administrators only. Project grants still filter project work. New operational assignees and target teams require eligibility. Due: Before Increment 2. | 03-access-control, AC-17, AC-18 | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-02** · Published-content correction and withdrawal<br>Service product owner and information owner | Adopt PUB-01–PUB-03: owner/administrator correction/withdrawal and administrator-only restoration, administrator-only revisions, unchanged progress timestamp on correction, export invalidation. Due: Before Increment 2 policy. Implement before publication to viewers. | 01-work-management, PUB-01–PUB-03. 03-access-control, AC-20 | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-03** · Everyday finding and following work<br>Service product owner | Adopt title/ID search, fixed My tasks, in-app assignment/comment/status notifications and the KX interaction baseline. Use no email/push or saved views. Due: Before Increment 2. | 01-work-management, FND-01, MY-01, NT-01–NT-03, KX-01–KX-09. DEC-17 revises KX-01, KX-09 and NT-03. KX-02 and FND-01 use the DEC-26 display ID | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-04** · Creation, assignment and lifecycle defaults<br>Service product owner with technical lead | Require:<br>- nonblank project/task name/title<br>- project status Planned, priority Low/Medium/High default Medium, task status To Do<br>- project dates optional with target not before start<br>- zero or more eligible assignees<br>- explicit/contextual team selection<br>- all four-state transitions<br>- card order as decided by DEC-23 (manual order per board)<br>- 30-day Done display<br>- LIF-01/LIF-02 write locks and explicit exceptions.<br>Preserve confirmed creator-owner rule. Due: Before Increment 2. | 01-work-management, KX-04, KX-05, LIF-01, LIF-02. DEC-23 revises KX-04 ordering (manual order). OI-03 is closed. Superseded option text: "stable entry-time order" (removed from the recommended choice because DEC-23 replaces it) (revised 2026-12-02, R-055, DEC-23) | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-05** · Concurrency, task history and bulk actions<br>Product owner and technical lead | Adopt CON-01 move/workflow/scope revisions and ACT-01 activity. Adopt BK-01/BK-02 selected batches of at most 100 for assignee replacement, responsible team and Done archive. No bulk project links. Due: Concurrency/history contract before Increment 2. Bulk details before Increment 3. | ARCHITECTURE.md, CON-01. 01-work-management, ACT-01, BK-01, BK-02 | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-06** · Identity and local development<br>Technical lead with identity owner | Approve ID-01 issuer/subject-only identity and selected OIDC adapter. LOCAL-01/02 dev-only Dex. No email fallback or production bypass. Demonstrate local sign-in and identity regressions before Increment 2. Due: Before Increment 2. | ARCHITECTURE.md, ID-01, LOCAL-01, LOCAL-02. The proposed adapter is now Authlib (P, DEC-15) | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected. The proposed OIDC library (Authlib) stays P. |
| **DEC-07** · Single policy boundary and CSP<br>Technical lead | Approve POL-01–03 and CSP-01: explicit actor-scoped selectors/action checks, negative cross-surface cases, no initial report-result cache and eval-free enforced browser policy. Due: Policy contract and foundation evidence before Increment 2. | ARCHITECTURE.md, POL-01–POL-03, CSP-01. Live events also pass this boundary (03-access-control, AC-27) | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-08** · Asynchronous exports<br>Technical lead with information owner | Approve same-image Compose worker with durable PostgreSQL jobs, one render, one pending job per user, 20 queued maximum, private 60-minute files stored in PostgreSQL and disclosure revalidation. Approve bounded retries/backoff and terminal failures. Use three milestones. First, the design and its feasibility evidence are approved before Increment 2. Second, the resource budgets are approved before Increment 6 begins. Third, the supported maxima come from the Increment 6 tests and are approved before release. Verify recovery before release. Due: the three milestones in this cell. (revised 2026-12-02, N-019, DEC-29) | ARCHITECTURE.md, JOB-01–JOB-05. Proposed queue: Procrastinate (P, ADR-0008). Export files are stored in PostgreSQL (DEC-29.2). 02-reporting, EX-02 (supported maxima). Superseded option text: "private 60-minute files" (storage not stated), "Approve renderer/resources from benchmark before reporting build" and "Due: Topology/failure contract before Increment 2; numeric resource limits before Increment 6." | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected. The proposed queue library (Procrastinate, ADR-0008) and PDF renderer (WeasyPrint) stay P. |
| **DEC-09** · Session and offboarding policy<br>Service owner with identity owner | Approve proposed 30-minute idle/eight-hour absolute middleware and coordinated local suspension plus Okta unassignment. Set a named operator and revocation window. Use automation if manual timing cannot meet that window. Due: Policy before session build. Process and staging evidence before pilot. | 04-non-functional-and-operations, SES-01 (policy), OPS-02. ARCHITECTURE.md, SES-01 (implementation). Refer to OI-04 | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected. The named operator for leaver suspension and Okta unassignment is the requester. The revocation window is one business day. There is no automation (DEC-31.3). OI-04 is closed |
| **DEC-10** · Reporting and publication field defaults<br>Service product owner | Adopt exact field mappings, proposed risk fields/statuses, optional responsibility, filter/archive semantics, Europe/London reporting dates, elapsed update age and 500-character Summary extract after review. Due: Risk/update defaults before Increment 4. Reporting defaults before Increment 5. | 02-reporting, field mappings and FL rules. 01-work-management, risk and issue record | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |
| **DEC-11** · Operations, versions and acceptance conditions<br>Service owner and development operational lead | Select supported version pins/host, approve performance/browser/accessibility/retention proposals and the availability tradeoff. Preserve 24-elapsed-hour RPO and four-supported-hour RTO. Due: Relevant component before use. Production inputs before pilot. | 04-non-functional-and-operations, OPS-01. ARCHITECTURE.md (versions) | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected. The proposals for performance, browsers, WCAG 2.2 AA, retention and 99.5% availability on one VM are selected. Versions are pinned for each component when that component is introduced. PostgreSQL is version 17 (DEC-31.5). The confirmed RPO and RTO stay. Python 3.14 stays P until the backend component is built |
| **DEC-12** · Delegated risk updates — optional<br>Service product owner | Optionally adopt OPT-01 for eligible responsible Contributors to edit action notes/status only. Otherwise retain owner/administrator-only management. Due: Before Increment 4 if selected. | 01-work-management, OPT-01. 03-access-control, AC-11 | Selected (C) by DEC-31.1 (2026-12-02). OPT-01 is not adopted. Owner/administrator-only risk management stays |
| **DEC-13** · Administrator-selected initial owner — optional<br>Service product owner | Optionally adopt OPT-02. Otherwise retain create-then-transfer. Due: Before implementing optional creation shortcut. | 01-work-management, OPT-02. 03-access-control, AC-05 | Selected (C) by DEC-31.1 (2026-12-02). OPT-02 is not adopted. Create-then-transfer stays |
| **DEC-14** · Delivery and handover baseline<br>Service product owner and development lead | Adopt the seven-increment plan, atomic acceptance catalogue, small/scale fixture profiles and generated repository handoff. Record actual approver, decision date, chosen option and evidence per decision. Due: Before Increment 2 planning baseline. | 06-delivery-and-acceptance, implementation sequence, TEST-01, FIX-01–FIX-03, DOC-01 | Selected (C) by DEC-31.1 (2026-12-02). The recommended choice is selected |

## 5 Decisions DEC-15–DEC-31 (2026-12-02)

These decisions are C. The requester selected them on 2026-12-02. The approver name is to record. The detailed rules that implement them are P until approved (refer to OI-05). DEC-31.4 closed OI-05 on 2026-12-02. A separate packet changes the markers in the owning documents (refer to section 5.10). (revised 2026-12-02, DEC-31)

| ID | Decision (C) |
|---|---|
| **DEC-15 Stack** | Use **FastAPI + React** instead of Django + HTMX. This supersedes the confirmed §13 stack row "Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose". Retained: Python, Tailwind CSS, PostgreSQL, Docker Compose on Linux, one application with shared business rules, built and maintained by the internal team with AI tools. Reason: richer Kanban interaction (drag and drop, optimistic updates, live updates) and one documented API that the UI and later integrations share. Accepted cost: the team must build administration screens (no Django admin), and the team maintains a TypeScript front end and its build toolchain |
| **DEC-16 Configurable fields** | Provide Monday-style **custom fields** so that new data needs no code change. Two tiers: **organisation fields** defined by service administrators, usable in portfolio filters, reports and exports. **Project custom fields** defined by a project's owner (or an administrator) for that project's own records. **Projects, tasks and risks/issues** can have custom fields. First-release field types: **text, long text, number, date, single-select (coloured options), multi-select (tags), person, checkbox, URL** |
| **DEC-17 Real-time** | Changes made by one user appear for other users who view the same board, task or project **within about 1 second**, without a manual refresh. This supersedes D-01's "appears in the other on its next refresh" and the refresh-only behaviour in KX-01, KX-09 and NT-03 |
| **DEC-18 Scope** | First-release scope is **Kanban (project boards and team boards) plus portfolio reporting**, as the spec defines, plus configurable fields and real-time updates. Not in the first release:<br>- calendar, timeline/Gantt and other view types<br>- automations<br>- formula and relation fields<br>- task dependencies<br>- file attachments<br>- recurring items<br>- time tracking<br>- forms<br>- email notifications<br>- a PWA<br>- saved personal views (already C out of scope)<br>- Monday.com import |
| **DEC-19 API** | The application is **API-first internally**: the web UI uses only the same documented, versioned JSON API (OpenAPI), and the service layer enforces all rules. External access for other programs (personal access tokens, service accounts, scopes, webhooks, published client libraries) is **deferred until after the first release**. The design must not prevent it |

### 5.1 Record fields for DEC-15–DEC-19

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-15 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md v0.3 (stack, engineering contracts), ADR-0000, ADR-0008, section 2 of this document. 00-overview references [5]–[9], [12], [26], [31], [33] (withdrawn), [10] (kept) and [35]–[42] (added) (revised 2026-12-02, R-053) |
| DEC-16 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, CF-01–CF-14. 02-reporting, RCF-01–RCF-06. 03-access-control, AC-23–AC-26. 06-delivery-and-acceptance, AT-54 onward. ARCHITECTURE.md data model |
| DEC-17 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, RT-01–RT-07, D-01, KX-01, KX-09, NT-03. 03-access-control, AC-27. 06-delivery-and-acceptance, AT-54 onward. ARCHITECTURE.md real-time design |
| DEC-18 | Selected (C) | The requester, 2026-12-02 | To record | 00-overview, scope summary. 01-work-management, first-release boundaries. ARCHITECTURE.md (no attachments, object storage or virus scanning) |
| DEC-19 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md (API-first design, deferred external access). Refer to OI-04 (closed by DEC-31.3) (revised 2026-12-02, DEC-31) |

Interpretation note for DEC-19 (added 2026-12-02, R-050, DEC-29): The documented service boundary is one boundary with two parts. OpenAPI documents the HTTP API. A small live-message schema documents the live events. A live event carries only identifiers and a change type (DEC-29.1), so the schema stays small. The web UI uses only this boundary.

This note interprets DEC-19. It does not change the decision text.

### 5.2 Superseded rule text

**DEC-15** supersedes these confirmed rules. The text is kept so the trail stays visible.

- v1.11 section 13 (now ARCHITECTURE.md): "C: Adopt Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose on Linux. Keep one application with shared business rules. The internal development team builds with LLM/AI tools and maintains the service."
- v1.11 section 13 component rows: "Language and framework — C: Python and Django." "Page interaction — C: Django templates and HTMX." "Production web process — C: Gunicorn."
- v1.11 section 18, "Maintainer and stack" row: "C: Python/Django, templates/HTMX, Tailwind, PostgreSQL, Gunicorn and Docker Compose."

Retained as C: Python, Tailwind CSS, PostgreSQL, Docker Compose on Linux, one application with shared business rules, and an internal team that builds with AI tools.

**DEC-17** supersedes these rules. They were P in v1.11. They now live in 01-work-management.

- D-01: "A change made through one view appears in the other on its next refresh."
- KX-01: "Show last successful refresh time; a failed refresh keeps an explicit stale/error indicator." (RT-02 replaces this with a connection indicator.)
- KX-09: "Refresh after the actor's own save and on explicit Refresh; do not replace an open editor or move cards underneath an ongoing drag." (The refresh-only part is superseded. The protection of open editors and ongoing drags continues in RT-02 and RT-03.)
- NT-03: "Refresh on opening and, while the inbox indicator is visible, at most every 60 seconds; pause polling when the page is hidden." (RT-04 keeps the 60-second poll only as the fallback when the live connection is down.)

DEC-16, DEC-18 and DEC-19 supersede no confirmed rule text. DEC-16 interacts with DASH-01 (no overall health rating). Refer to OI-02 (closed by DEC-22, section 5.5).

### 5.3 Decisions DEC-20–DEC-27 (2026-12-02, afternoon)

These decisions are C. The requester selected them on 2026-12-02. The approver name is to record. The detailed rules that implement them are P until approved (refer to OI-05). DEC-31.4 closed OI-05 on 2026-12-02. A separate packet changes the markers in the owning documents (refer to section 5.10). (revised 2026-12-02, DEC-31)

| ID | Decision (C) | Closes |
|---|---|---|
| **DEC-20 Build** | Build the service. No build-or-buy evaluation. ADR-0000 becomes **Accepted: build**. Its evaluation plan is withdrawn and kept only as history | OI-08 |
| **DEC-21 Custom fields for dates, priority and labels** | Custom date, single-select and multi-select fields are valid ways to record task dates, priority, labels and similar data. They have no system behaviour: no attention flags, no deadline reminders, no notifications. The v1.11 first-release boundary "task due dates, task priority … labels … have not been requested" stays true for built-in features | OI-06 |
| **DEC-22 RAG rating** | Add a built-in, **manual RAG rating** on projects: Red, Amber or Green, set by the project owner (or an administrator) with a short reason. It is shown, filtered and exported in portfolio reporting. This supersedes in part the confirmed rule DASH-01 "existing project information; no overall health rating" and related wording in DB-03, AT-47 and the M-rules. Still true: the system never **calculates** a health rating or score, and the five attention indicators stay separate and are never combined | OI-02 |
| **DEC-23 Manual card order** | Users can reorder cards within a column by drag and drop. Each board has its **own order**: reordering on a project board does not change the team board, and the reverse. This supersedes KX-04's state-entry ordering, "Same-column drops do nothing" and "manual ranking … remain unselected" | OI-03 |
| **DEC-24 Sort boards by custom fields** | Boards offer a temporary **Sort by** choice, including custom fields. The choice is not saved (saved personal views stay out of scope). While a sort is active, drag-to-reorder is off. When a user clears the sort, the manual order returns. Sorting by custom fields is **only** on boards: report tables, dashboards, My tasks and search keep their existing sort rules | — (new question) |
| **DEC-25 No migration** | No migration from Monday.com or any other tool is required. SC-01 ("no existing tool to migrate from") stands. Remove every remaining "replace Monday.com" statement, keeping only history notes | OI-01 |
| **DEC-26 Display IDs** | Tasks show a readable ID such as `T-1042` from a sequence. KX-02 and FND-01 use it. Project and risk/issue prefixes are `P-` and `RI-`. They are C by DEC-27 (7). Original text: "Project and risk/issue prefixes follow the architecture proposal (P)" (revised 2026-12-02, R-045, DEC-29) | OI-07 |
| **DEC-27 Detail defaults** | Accepted by the requester on 2026-12-02: (1) an archived project's RAG rating cannot change until the project is restored. (2) A rated project can return to Not rated, with a reason. (3) Portfolio viewers see the current RAG rating, reason, date and who set it. Full RAG history is for the owner and administrators. (4) Board Sort by offers every sortable custom field available on the board, not only fields shown on cards. (5) A person field with several people sorts by the alphabetically first name. (6) After a drag to another column, the card goes to the bottom of that column on the other board. (7) Display-ID prefixes are `P-` for projects and `RI-` for risks/issues | Parts of OI-05 |

### 5.4 Record fields for DEC-20–DEC-27

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-20 | Selected (C) | The requester, 2026-12-02 | To record | ADR-0000 (Accepted: build, evaluation plan withdrawn as history). ARCHITECTURE.md v0.4. 00-overview, document map |
| DEC-21 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, first-release boundaries (DEC-21 note), CF-02, CF-03. 02-reporting, RCF-05. 06-delivery-and-acceptance, AT-99 |
| DEC-22 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, PR-02, PR-05. 02-reporting, DASH-01, DB-03, DB-05, FL-01, M-rules, M-09, RCF-06, dashboards, portfolio and project summary report fields, PDFs. 03-access-control, AC-10, AT-91. 06-delivery-and-acceptance, AT-47, AT-93, AT-94, increments, FIX-01, FIX-02. ARCHITECTURE.md, `project` data model. 00-overview, scope summary and glossary |
| DEC-23 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, KX-04, KX-10. 03-access-control, AC-08, AT-92. 06-delivery-and-acceptance, AT-95, AT-96, increments, FIX-01, FIX-02. ARCHITECTURE.md, manual order (rank) design. ADR-0008 (rank rebalancing job). 00-overview, scope summary and glossary |
| DEC-24 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, KX-11, CF-15. 02-reporting (report table sorting unchanged: DB-01, RP-01). 03-access-control, AC-08. 06-delivery-and-acceptance, AT-97, increments. ARCHITECTURE.md, board sort design. 00-overview, scope summary and glossary |
| DEC-25 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, SC-01 (DEC-25 note). 00-overview, scope summary. ARCHITECTURE.md ("replace Monday.com" text removed) |
| DEC-26 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, KX-02, FND-01. 06-delivery-and-acceptance, AT-98, increments. ARCHITECTURE.md, display numbers |
| DEC-27 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, PR-05, KX-04, KX-11, CF-15. 03-access-control, AC-10 note. 06-delivery-and-acceptance, DEC-27 test outcomes. ARCHITECTURE.md, sections 5.3, 5.4. The accepted clauses are no longer in the OI-05 approval scope (revised 2026-12-02, R-045) |

### 5.5 Superseded rule text for DEC-20–DEC-26

**DEC-22** supersedes in part these confirmed rules. The text is kept so the trail stays visible.

- DASH-01 (now 02-reporting): "DASH-01 Health — C: Existing project information; no overall health rating."
- Related confirmed wording (now 02-reporting and 06-delivery-and-acceptance): DB-03 "without combining them into an overall health rating or score", the portfolio status and project summary report rows "no overall health rating", and AT-47 "Use existing project information without an overall health rating or score."

Retained as C: the system never calculates a health rating or score. The five attention indicators stay separate and are never combined with each other or with the RAG rating.

**DEC-23** supersedes these rules. KX-04 was P in v1.11. It now lives in 01-work-management.

- KX-04: "Order each column by current-state entry timestamp ascending, then task ID ascending. New tasks and cross-column moves append to the destination. Comments, title/description edits and assignee changes do not change position. Same-column drops do nothing; manual ranking and task priority remain unselected."

Retained from KX-04: paging (50 cards per column, Load more, total count). Comments and edits still never change position. Task priority stays unselected as a built-in feature (see DEC-21).

**DEC-20** withdraws the ADR-0000 evaluation plan. The plan stays in ADR-0000 as history. **DEC-25** confirms SC-01 and removes the "replace Monday.com" statements. DEC-21, DEC-24 and DEC-26 supersede no confirmed rule text.

### 5.6 Decision DEC-28 (2026-12-02, independent review)

DEC-28 is C. The requester selected it on 2026-12-02, when they accepted the triage of the independent review (refer to section 8.5). The approver name is to record. The detailed rules that implement it are P until approved (refer to OI-05). (added 2026-12-02, DEC-28) DEC-31.4 closed OI-05 on 2026-12-02. A separate packet changes the markers in the owning documents (refer to section 5.10). (revised 2026-12-02, DEC-31)

| ID | Decision (C) | Finding |
|---|---|---|
| **DEC-28.1 Project move** | When a task moves to another project, its values in the old project's custom fields are removed from the task. They stay only in the administrator audit. They are never shown in the new project, even after a field promotion | R-007 |
| **DEC-28.2 Export size** | Each report and mode has a supported maximum, agreed from load tests. A request for more than this maximum is refused with a clear message that suggests narrower filters. There is never a partial file | R-011 |
| **DEC-28.3 Person fields** | Each person field has a setting, single or multiple, with at most 20 people. The person picker shows name and team only, never email | R-030 |
| **DEC-28.4 Sequential display IDs** | The inference risk is accepted and recorded as accepted risk AR-01 (section 5.7) | R-032 |
| **DEC-28.5 Restore** | The development operational lead replays access-administration events from the off-host security log before the service opens again. Fresh sign-in is required | R-012 |
| **DEC-28.6 One API replica** | One API replica in the first release. Deploys cause a brief downtime outside working hours | R-043 |
| **DEC-28.7 No dashboard hint** | No dashboard "new changes" hint in the first release. RP-08 is withdrawn. Dashboards refresh on load and on Refresh | R-016 |

#### 5.6.1 Record fields for DEC-28

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-28.1 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, CF-17 (and CF-14 promotion). 06-delivery-and-acceptance, tests in AT-120–AT-139. ARCHITECTURE.md, data model |
| DEC-28.2 | Selected (C) | The requester, 2026-12-02 | To record | 02-reporting, EX-02 (and DASH-06, RP-02, PDF-01, EX-01). 06-delivery-and-acceptance, load tests for the export maximum. ARCHITECTURE.md, JOB-02. DEC-08 (numeric resource limits) |
| DEC-28.3 | Selected (C) | The requester, 2026-12-02 | To record | 01-work-management, CF-16 (and CF-08, CF-11). 03-access-control, AC-26. ARCHITECTURE.md, data model |
| DEC-28.4 | Selected (C) | The requester, 2026-12-02 | To record | Section 5.7, AR-01. DEC-26. 01-work-management, FND-01 |
| DEC-28.5 | Selected (C) | The requester, 2026-12-02 | To record | 04-non-functional-and-operations, OPS-03. Section 7 of this document (restore row). ARCHITECTURE.md, restore procedure |
| DEC-28.6 | Selected (C) | The requester, 2026-12-02 | To record | 04-non-functional-and-operations (deployment and availability). ARCHITECTURE.md, deployment. DEC-11 (availability tradeoff) |
| DEC-28.7 | Selected (C) | The requester, 2026-12-02 | To record | 02-reporting, RP-08 (withdrawn). 01-work-management, RT-06. ARCHITECTURE.md, real-time design |

#### 5.6.2 Superseded rule text for DEC-28

**DEC-28.7** withdraws these rules. They were P. The text is kept so the trail stays visible.

- RP-08 (02-reporting): "The “New changes available” notice must not disclose anything the user cannot read. The server sends it only for changes inside the user’s current authorised report scope, under 03-access-control, AC-27. The notice carries no record names, values or counts."
- RT-06 (01-work-management), last sentence: They can show "New changes available — Refresh".

**DEC-28.6** replaces the architecture proposal (P) of one or two API replicas with a script that replaces them one at a time. It supersedes no confirmed rule text.

DEC-28.2 does not change the confirmed rule that an output contains all matching records. A request for more than the supported maximum is refused, so no output is ever partial. DEC-28.1 and DEC-28.3–DEC-28.5 supersede no confirmed rule text.

### 5.7 Accepted risks

An accepted risk is a known risk that the requester decided to accept and not to fix. It is not a defect. Each entry names the decision that accepted it. (added 2026-12-02, R-032, DEC-28)

| ID | Risk | Source | Accepted by / date | Approver | Basis and conditions |
|---|---|---|---|---|---|
| AR-01 | Sequential display IDs such as `T-1042` (DEC-26) let a user who sees two IDs infer roughly how many records were created between them. This includes records outside the user's scope. A gap does not prove that a hidden record exists, because a rolled-back transaction also uses a number | R-032. Accepted by DEC-28.4 | The requester, 2026-12-02 | To record | C: The risk is accepted. The value of the inference is negligible inside one organisation. DEC-26 is unchanged. P: The service must not expose sequence metadata or allocation counts. A display-ID lookup must give the same response for a missing record and a denied record (lookup rules: 01-work-management, FND-01) |

### 5.8 Decision DEC-29 (2026-12-02, re-check of the independent review)

DEC-29 is C. The requester selected it on 2026-12-02, when they approved the triage of the re-check in full (refer to section 8.6). The approver name is to record. The detailed rules that implement it are P until approved (refer to OI-05). (added 2026-12-02, DEC-29) DEC-31.4 closed OI-05 on 2026-12-02. A separate packet changes the markers in the owning documents (refer to section 5.10). (revised 2026-12-02, DEC-31)

| ID | Decision (C) | Finding |
|---|---|---|
| **DEC-29.1 Invalidation-only live events** | A live event carries only identifiers and a coarse change type. Examples: "task T changed", "task T left this board" and "board B column C changed". A live event never carries field values. The server sends an event only to recipients who are entitled to read the task in its old or new scope at send time. The client then refetches through the normal REST API, which applies POL-01. This replaces the field filtering in the hub, the delivered sets per connection and the replay with resume tokens. After a reconnect, the client refetches its open views. There is no event replay. The non-disclosure rule is entitlement-based. An event can name only a task that the recipient is entitled to read. Naming such a task is not a disclosure, even if the recipient never loaded it | S1 (R-001, R-002, R-005, N-003, N-005, N-022, most of N-004) |
| **DEC-29.2 Export files in PostgreSQL** | Export files are stored in PostgreSQL, in an `export_file` table with a bytea column. Retention is 60 minutes. Publication is one transaction. It inserts the file and marks the job done. It checks the attempt number and the disclosure revision. Expiry is a `DELETE`. There is no private volume | S2 (N-007, N-008, most of R-018 and R-019) |
| **DEC-29.3 Access check before send** | The server checks each event against the committed access state immediately before it hands the event to the connection. A frame that was handed to the network before a revocation committed can still arrive. This is the accepted boundary. There is no grace period for an "observed revision" | N-001, R-003 |
| **DEC-29.4 One lock order** | The lock order is project, then board column, then task. There are no lock upgrades. ARCHITECTURE.md section 4.5 states the order once. Every other section refers to it | N-002 |
| **DEC-29.5 Browser state on sign-out or account switch** | URLs and return state hold IDs only, never names or values. On sign-out or account switch, the client clears history state, cached pages and stored query data before it renders anything. Authenticated responses use `Cache-Control: no-store` | N-017 |
| **DEC-29.6 Display-ID high-water mark** | Every hour, the current value of each display-ID sequence is written to the off-host security log. After a restore, each sequence is set to the last logged mark plus 1,000 | R-033 |
| **DEC-29.7 External document review closed** | External review of the document set is closed. The remaining implementation-detail items become tracked engineering items for the foundation spike and the acceptance tests: R-017, R-021, R-022, R-023, R-034, R-038, N-004, N-006 and N-009. They are not specified again in prose | Remaining implementation-detail items |

#### 5.8.1 Record fields for DEC-29

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-29.1 | Selected (C) | The requester, 2026-12-02 | To record | 03-access-control, AC-27, AT-84, AT-86, AT-100, AT-101, AT-102, AT-104, AT-107, AT-108. 01-work-management, RT-02, RT-03, RT-07. 06-delivery-and-acceptance, AT-62–AT-66. ARCHITECTURE.md Draft v0.6, section 6. DEC-19 interpretation note (section 5.1). OI-10 |
| DEC-29.2 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md Draft v0.6, section 7 and JOB-01–JOB-05. ADR-0008. 02-reporting, EX-02. DEC-08 |
| DEC-29.3 | Selected (C) | The requester, 2026-12-02 | To record | 03-access-control, AC-27. ARCHITECTURE.md Draft v0.6, section 6 |
| DEC-29.4 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md Draft v0.6, section 4.5 and every section that takes locks |
| DEC-29.5 | Selected (C) | The requester, 2026-12-02 | To record | 03-access-control, AC-29. ARCHITECTURE.md Draft v0.6 |
| DEC-29.6 | Selected (C) | The requester, 2026-12-02 | To record | 04-non-functional-and-operations, OPS-03. ARCHITECTURE.md Draft v0.6, section 12.5. AR-01 is unchanged |
| DEC-29.7 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md Draft v0.6, "Engineering items for the foundation spike". 06-delivery-and-acceptance (acceptance tests). Section 8.6 of this document |

#### 5.8.2 Superseded rule text for DEC-29

DEC-29 supersedes no confirmed rule text. DEC-17 (changes appear within about 1 second) is unchanged.

DEC-29.1 and DEC-29.3 replace these proposed (P) rules. The owning documents keep the trail in their revision notes.

- 03-access-control, AC-27 and section 2.5:
  - field filtering of events (rule 6)
  - removal events only for cards already sent to the connection (rule 12)
  - resume tokens (rule 14)
  - replay after a reconnect (rule 15).
- 01-work-management, RT-07: "After a reconnect, the client receives the missed events. If too many events were missed, the client reloads the board." The client now refetches its open views.
- ARCHITECTURE.md section 6: delivered sets per connection, resume tokens, event replay and the grace period until the hub observes a revocation (sections 6.3–6.4).

DEC-29.2 selects PostgreSQL storage for the temporary export files. JOB-03 (P) allowed a private volume or PostgreSQL. The private volume option is withdrawn.

### 5.9 Decision DEC-30 (2026-12-02, open items OI-09 and OI-10)

DEC-30 is C. The requester (the service product owner) accepted the recommendations on open items OI-09 and OI-10 on 2026-12-02. The approver name is to record. The detailed rules that implement it are P until approved (refer to OI-05). (added 2026-12-02, DEC-30) DEC-31.4 closed OI-05 on 2026-12-02. A separate packet changes the markers in the owning documents (refer to section 5.10). (revised 2026-12-02, DEC-31)

| ID | Decision (C) | Closes |
|---|---|---|
| **DEC-30.1 More High findings in GATE-I2** | The High findings of the independent review (R-001–R-015) join GATE-I2. The High findings of its re-check (N-001, N-002, N-005, N-007, N-008, N-017) also join GATE-I2. They join alongside the ten original High findings (section 3). Each of these findings closes with its document fix and the matching foundation evidence (a test result or spike evidence) | OI-09 |
| **DEC-30.2 No Redis** | Redis is dropped. PostgreSQL `LISTEN/NOTIFY` becomes the fan-out of live events, as the proposal in ARCHITECTURE.md section 17, question 9 describes. The relay's live consumer sends `NOTIFY` with the internal message, or the hub reads the outbox directly when notified. If there is a second API replica, it also listens on PostgreSQL | OI-10 |

#### 5.9.1 Record fields for DEC-30

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-30.1 | Selected (C) | The requester, 2026-12-02 | To record | 06-delivery-and-acceptance, GATE-I2 and the GATE-I2.P note. Section 3 of this document. OI-09. 00-overview, review position. 03-access-control, section 6 (OI-09 row). ARCHITECTURE.md Draft v0.7, sections 16 and 17 |
| DEC-30.2 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md Draft v0.7, sections 2, 3.4, 3.6, 5.3, 6, 12, 13, 17 and 18. ADR-0008, validation 2, 4 and 9. 04-non-functional-and-operations, OPS-01 note. 06-delivery-and-acceptance, Increments 1, 2, 5 and 6, DEV-02 and AT-133. OI-10. DEC-28.6, DEC-29.1 |

#### 5.9.2 Superseded rule text for DEC-30

DEC-30.1 revises confirmed rule text. GATE-I2 (C, 06-delivery-and-acceptance) read: "Settle all ten High review findings before Increment 2 begins." GATE-I2 now also names the High findings that DEC-30.1 adds. 06-delivery-and-acceptance keeps the old text in a "Superseded by DEC-30" note.

DEC-30.2 supersedes no confirmed rule text. DEC-15 named no Redis. DEC-30.2 replaces these proposed (P) rules. The owning documents keep the old text in "Superseded by DEC-30" notes:

- 04-non-functional-and-operations, OPS-01 note: degraded operation without Redis.
- 06-delivery-and-acceptance:
  - Redis in the Increment 1 stack and in the DEV-02 local stack
  - the operation without Redis in Increment 2
  - AT-133 (operation without Redis) and its parts in Increments 2, 5 and 6.
- ARCHITECTURE.md: Redis pub/sub, the `redis` container and the degraded mode without Redis. The architecture edits its prose in place. Its change log (section 19) keeps the trail.
- ADR-0008: validation 2, 4 and 9.

### 5.10 Decision DEC-31 (2026-12-02, answers to the remaining open items)

DEC-31 is C. On 2026-12-02 the requester (the service product owner) answered every remaining open item. The approver name is to record. (added 2026-12-02, DEC-31)

This version records the decision only. The C / P markers in 00-overview to 06-delivery-and-acceptance, ARCHITECTURE.md and the ADRs are not changed in this version. A separate packet applies the marker changes of DEC-31.2 and DEC-31.4. Until then, DEC-31 in this register is the record of the decision. (added 2026-12-02, DEC-31)

| ID | Decision (C) | Closes |
|---|---|---|
| **DEC-31.1 DEC-01–DEC-14 selected** | The requester selects every entry DEC-01–DEC-14 (section 4):<br>- DEC-01–DEC-08, DEC-10, DEC-11 and DEC-14: the recommended choice is selected.<br>- DEC-09: the recommended choice is selected. The named operator for leaver suspension and Okta unassignment is the requester. The revocation window is one business day. There is no automation (DEC-31.3).<br>- DEC-11: the proposals for performance, browsers, WCAG 2.2 AA, retention and 99.5% availability on one VM are selected. Versions are pinned for each component when that component is introduced. PostgreSQL is version 17 (DEC-31.5). The confirmed RPO and RTO stay.<br>- DEC-12: OPT-01 is not adopted. Owner/administrator-only risk management stays.<br>- DEC-13: OPT-02 is not adopted. Create-then-transfer stays | The status line of section 4 |
| **DEC-31.2 Adopted rules confirmed** | Each requirement that a selected DEC entry adopts as a whole becomes C. The rules for OPT-01 and OPT-02 are "Not adopted (DEC-31.1)". They are not deleted. Where a row mixes P with O inputs that are still open, only the P part becomes C. A rule that no selected entry adopts as a whole stays P. DEC-31.1 adopts the provider-independent rules, not the proposed libraries (for example Authlib, Procrastinate and WeasyPrint). This version does not change the markers in the owning documents. A separate packet applies them. | — |
| **DEC-31.3 No Okta API service app** | There is no Okta API service app. Leaver handling stays manual: the requester acts within one business day (DEC-09). API Access Management is necessary only if external API access (DEC-19) is added later | OI-04 |
| **DEC-31.4 Detail rules approved** | The requester approves all the detail rules as written, with the proposed due gates. The named rules are:<br>- RT-02–RT-07, AC-27, KX-10 and KX-11.<br>- The architecture's rank and sort design.<br>- CF-04–CF-15 and AC-23–AC-26.<br>- PR-05, M-09 and RCF-01–RCF-06.<br>- The acceptance tests AT-91–AT-99 and AT-100–AT-139.<br>These rules are C. The due gates do not change. This version does not change their markers in the owning documents. A separate packet applies them.<br>Scope note: this register also includes these IDs under "all the detail rules":<br>- LIF-03, D-06, CF-16 and CF-17.<br>- RCF-07, EX-02 and RP-09.<br>- AC-28, AC-29, OPS-03 and OPS-04.<br>- The live-update metric in 04-non-functional-and-operations.<br>The approver must confirm this scope. The approver is to record. | OI-05. |
| **DEC-31.5 Shared PostgreSQL 17** | Development and production use an existing, centrally managed PostgreSQL 17 instance. The service does not run its own database container. The consequences are:<br>- The application generates UUIDv7 primary keys in Python. The database function for UUIDv7 exists only from version 18. The server still checks client-supplied IDs.<br>- The application connects to the central instance with TLS.<br>- Automated tests and CI use PostgreSQL 17 in testcontainers, so that tests match the production version. Development connects to the existing development instance.<br>- The central database service provides backups, point-in-time recovery and restore. The application team does not.<br>- The confirmed RPO (24 elapsed hours) and RTO (four supported hours) do not change. Evidence that the central service meets them is open item OI-11.<br>- Open items OI-11–OI-14 record the other inputs that the database service owner must supply. | Adds OI-11–OI-14. |

Requester answers of 2026-12-02 that DEC-31 also records: (added 2026-12-02, DEC-31)

- Python version: the requester chose Python 3.14. The version stays P until the backend component is built (DEC-11, DEC-31.1).
- "The whole service": 04-non-functional-and-operations states twice that the development team operates the whole service (C). "The whole service" is the application service. The central PostgreSQL 17 instance is an external dependency, which the database service owner runs (DEC-31.5). The text of 04 does not change.
- The 5-second closure value in AC-27 (03-access-control) stays P. The closure behaviour is part of the DEC-31.4 approval.
- Language answers: the requester answered the wording points S1–S6 of the language pass. The answers are in docs/STE-CHECKLIST.md, section "Answers (2026-12-02, DEC-31)". The separate packet applies the wording changes.

#### 5.10.1 Record fields for DEC-31

| ID | Status | Decided by / date | Approver | Affected documents and IDs |
|---|---|---|---|---|
| DEC-31.1 | Selected (C) | The requester, 2026-12-02 | To record | Sections 1 and 4 of this document. 01-work-management, OPT-01, OPT-02 (not adopted). Every document that holds an affected ID of DEC-01–DEC-14 (markers in the separate packet) |
| DEC-31.2 | Selected (C) | The requester, 2026-12-02 | To record | The markers of the adopted rules in 00-overview to 06-delivery-and-acceptance, ARCHITECTURE.md and the ADRs. A separate packet changes them |
| DEC-31.3 | Selected (C) | The requester, 2026-12-02 | To record | OI-04. 06-delivery-and-acceptance, AT-135 (not adopted). 04-non-functional-and-operations, OPS-02 automation option. DEC-09, DEC-19 |
| DEC-31.4 | Selected (C) | The requester, 2026-12-02 | To record | OI-05 and the rules and tests in its approval scope (section 6). A separate packet changes their markers |
| DEC-31.5 | Selected (C) | The requester, 2026-12-02 | To record | ARCHITECTURE.md Draft v0.8 (diagram, data model, real-time, background work, deployment, testing, summary). ADR-0008, validation and Consequences. 04-non-functional-and-operations, operating targets and recovery, section 7.1. 06-delivery-and-acceptance, DEV-01, DEV-02, Increments 1 and 7. 00-overview, reference [28]. Section 7 of this document. OI-11–OI-14 |

#### 5.10.2 Superseded rule text for DEC-31

DEC-31.1 replaces the "awaiting decision" status of DEC-01–DEC-14. Section 1 and section 4 keep the old text in "Superseded by DEC-31" notes.

DEC-31.1 (DEC-12, DEC-13) does not adopt OPT-01 and OPT-02. Their text stays in 01-work-management, marked "Not adopted (DEC-31.1)". The confirmed rules that they proposed to amend stay unchanged.

DEC-31.3 does not adopt the OPS-02 automation option. AT-135 checks only this option, so 06-delivery-and-acceptance marks it "Not adopted (DEC-31.3)". It does not run.

DEC-31.5 replaces these proposed (P) rules. The owning documents keep the old text in "Superseded by DEC-31.5" notes or change logs:

- ARCHITECTURE.md: PostgreSQL version 18, UUIDv7 generation in the database, the `postgres` container and its named volume, and the backup design that the application team runs (pgBackRest).
- ADR-0008: validation 1 (PostgreSQL 18 in testcontainers) and the pgBackRest sentence in Consequences.
- 04-non-functional-and-operations and section 7 of this document: backups and restore that the development operational lead runs.

DEC-31.5 also supersedes one confirmed clause. The development team no longer owns the database backups. The central database service provides them. Two documents held the clause:

- 06-delivery-and-acceptance, DEV-01.
- 04-non-functional-and-operations, section 7.1.

> Superseded by DEC-31.5 (06-delivery-and-acceptance, DEV-01): "C: The development team owns the application, hosting, monitoring, backups and recovery."
>
> Superseded by DEC-31.5 (04-non-functional-and-operations, section 7.1): "C: The development team owns the application, hosting, monitoring, backups and recovery."

The new C text in both documents is "The development team owns the application, hosting, monitoring and recovery." A second C sentence states that the central database service provides the database, its backups, point-in-time recovery and database restore. The confirmed RPO and RTO stay unchanged.

DEC-31.1–DEC-31.4 supersede no confirmed rule text.

## 6 Open items (2026-12-02)

Open items are O. Owner and due gate are to record unless stated. Closed items keep their original text as history.

| ID | Status | Open item | Related IDs |
|---|---|---|---|
| OI-01 | **Closed** by DEC-25 (2026-12-02) | SC-01 says there is no existing tool to migrate from. The architecture said the tool replaces Monday.com. Confirm which is true, and whether any existing data must be imported | SC-01, DEC-18, DEC-25 |
| OI-02 | **Closed** by DEC-22 (2026-12-02) | Confirm that administrator-created fields such as "RAG status" are acceptable alongside DASH-01 (no overall health rating) | DASH-01, RCF-06, DEC-16, DEC-22 |
| OI-03 | **Closed** by DEC-23 (2026-12-02) | KX-04 has no manual ranking, and a drop within the same column does nothing. Users of Kanban tools usually expect to reorder cards. Recommend reconsidering this under DEC-04 | KX-04, DEC-04, DEC-23 |
| OI-04 | **Closed** by DEC-31.3 (2026-12-02) | Okta licence: confirm whether an Okta API service app for automatic leaver handling is allowed (OPS-02 automation option). API Access Management is needed only when external API access (DEC-19) is added later | OPS-02, DEC-09, DEC-19, DEC-31.3 |
| OI-05 | **Closed** by DEC-31.4 (2026-12-02) | Approve the configurable-field detail rules CF-04–CF-14 and RCF-01–RCF-06, and the real-time rules RT-02–RT-07 and AC-27. Proposed due gates:<br>- RT-02–RT-07 and AC-27 before Increment 2.<br>- CF-04–CF-14 and AC-23–AC-26 before Increment 3.<br>- RCF-01–RCF-06 before Increment 5.<br>Also approve the DEC-22–DEC-24 detail rules PR-05, KX-10, KX-11, CF-15, M-09 and acceptance tests AT-91–AT-99, and the architecture's rank and sort design. Proposed due gates agree with the increments in 06-delivery-and-acceptance: KX-10, KX-11 (standard fields) and the rank design before Increment 2. CF-15 and the custom-field sort design before Increment 3. PR-05 before Increment 4. M-09 before Increment 5 (revised 2026-12-02, DEC-22, DEC-23, DEC-24). Removed from the approval scope: the clauses that DEC-27 accepted are C. They are:<br>- the archived-project RAG lock, the return to Not rated and the RAG audience (PR-05)<br>- Sort by every sortable custom field and the multi-person sort rule (KX-11, CF-15)<br>- bottom placement on the other board (KX-04)<br>- the `P-` and `RI-` display-ID prefixes.<br>The other clauses of those rules stay in scope. Added to the approval scope:<br>- the detail rules for the independent review, LIF-03, D-06, CF-16, CF-17, RCF-07, EX-02, RP-09, AC-28, AC-29, OPS-03, OPS-04<br>- the live-update metric in 04-non-functional-and-operations<br>- acceptance tests AT-100–AT-139.<br>The DEC-28 parts themselves are C. Proposed due gates: LIF-03, AC-28 and AC-29 before Increment 2. CF-16, CF-17 and D-06 before Increment 3. RCF-07 before Increment 5. EX-02 (the rule) and RP-09 before Increment 6 begins. The EX-02 numeric maximums come from the Increment 6 load tests (06-delivery-and-acceptance, AT-125) and are approved before the Increment 6 release. OPS-03, OPS-04 and the live-update metric before Increment 7. Each acceptance test is approved with the rule it checks (revised 2026-12-02, R-045, DEC-27, DEC-28). The DEC-08 resource budgets are approved before Increment 6 begins. The supported maxima are approved before release (DEC-08, three milestones). Removed text: "with the DEC-08 numeric resource limits" after "before the Increment 6 release". The rules revised for DEC-29 (AC-27, AC-29, RT-02, RT-03, RT-07, OPS-03 and the architecture contracts) stay in scope with their existing due gates. DEC-29 itself is C. The DEC-29.7 engineering items are tracked in the architecture. They are not approved as prose rules (revised 2026-12-02, N-019, DEC-29) | CF-04–CF-14, CF-15, CF-16, CF-17, RCF-01–RCF-07, RT-02–RT-07, AC-27, AC-28, AC-29, PR-05, KX-10, KX-11, LIF-03, D-06, EX-02, RP-09, OPS-03, OPS-04, M-09, AT-91–AT-139, DEC-16, DEC-17, DEC-22, DEC-23, DEC-24, DEC-27, DEC-28, DEC-31.4 |
| OI-06 | **Closed** by DEC-21 (2026-12-02). Note: DEC-24 lets users sort boards by these fields, so "no ordering" holds only for the default order and outside boards | Task due dates, task priority and labels were "not requested" (01-work-management, first-release boundaries). Custom date, single-select and multi-select fields let administrators or owners add them anyway. Confirm this is acceptable, on the basis that such fields have no system behaviour (no deadline flags, no ordering, no notifications) | DEC-16, DEC-18, CF-02, CF-03, KX-02, RCF-05, DEC-21 |
| OI-07 | **Closed** by DEC-26 (2026-12-02) | Readable task and project IDs: KX-02 and FND-01 need a stable ID that people can see and search for. The architecture proposes display numbers such as T-1042. Confirm the format | KX-02, FND-01, ARCHITECTURE.md §5, DEC-26 |
| OI-08 | **Closed** by DEC-20 (2026-12-02) | Build vs buy: v1.11 §13 already recorded as C that the internal team builds the service, and DEC-15 selects a build stack. Decide whether ADR-0000 is closed as "build" or whether the evaluation still runs | ADR-0000, DEC-15, DEC-20 |
| OI-09 | **Closed** by DEC-30.1 (2026-12-02) | Do the High findings of the independent review (R-001–R-015 and N-001, N-002, N-005, N-007, N-008, N-017) join GATE-I2 alongside the ten original High findings? Recommended: yes. Its document fix and the matching foundation evidence close each finding (added 2026-12-02, DEC-29) | GATE-I2 (06-delivery-and-acceptance), section 3, section 8.5, section 8.6, DEC-30.1 |
| OI-10 | **Closed** by DEC-30.2 (2026-12-02) | Redis (architecture question 9). With one API replica (DEC-28.6) and invalidation-only events (DEC-29.1), Redis is optional. P proposal: use PostgreSQL LISTEN/NOTIFY for the fan-out of live events and drop Redis. Confirm or reject (added 2026-12-02, DEC-29) | ARCHITECTURE.md, question 9. DEC-28.6, DEC-29.1. 04-non-functional-and-operations, OPS-01. DEC-30.2 |
| OI-11 | Open | Backup and recovery: the central database service's backups and point-in-time recovery meet the confirmed RPO (24 elapsed hours) and RTO (four supported hours). A restore-test record is necessary before the pilot. Owner: the database service owner. (added 2026-12-02, DEC-31) | DEC-31.5, 04-non-functional-and-operations (operating targets and recovery), OPS-03, section 7 (restore row), 06-delivery-and-acceptance (pilot recovery evidence) |
| OI-12 | Open | Roles and features on the central instance:<br>- A migration (owner) role for the Alembic DDL. This role creates every table, including the UNLOGGED tables such as `export_file` (DEC-29.2).<br>- A separate least-privilege runtime role. It gets only the data permissions that the application needs.<br>- Permission for the migration role to create UNLOGGED tables.<br>- The extensions that the architecture uses, for example `pg_trgm` (ARCHITECTURE.md section 8).<br>Owner: the database service owner. (added 2026-12-02, DEC-31) | DEC-31.5. DEC-29.2. ARCHITECTURE.md sections 3.4, 7.5, 8 and 12. |
| OI-13 | Open | Connections and notifications:<br>- Enough connections for the API, the worker and the live `LISTEN` connection.<br>- The central service allows `LISTEN/NOTIFY` on a session-level connection.<br>A transaction-pooling connection pooler cannot carry `LISTEN`. Thus the live listener needs a direct or session-pooled connection (DEC-30.2). Owner: the database service owner. (added 2026-12-02, DEC-31) | DEC-31.5. DEC-30.2. ARCHITECTURE.md sections 6.2 and 12. ADR-0008. |
| OI-14 | Open | Operations:<br>- Maintenance windows.<br>- The version upgrade policy, from 17 to later versions.<br>- Monitoring access.<br>- The network and TLS rules between the application VM and the instance.<br>- Personal, development-only credentials for each developer on the development instance (ARCHITECTURE.md, LOCAL-02).<br>Owner: the database service owner. (added 2026-12-02, DEC-31) | DEC-31.5. DEC-11. ARCHITECTURE.md sections 3.5 and 12, LOCAL-02. |

## 7 Deployment responsibilities (v1.11 section 37)

O: It is necessary to supply the actual accountable people and calendar dates. The roles and relative due gates in this section are P. They do not invent organisational assignments, hostnames or credentials. Keep secret values outside the register.

| Input and accountable role | Due gate / required evidence |
| :---- | :---- |
| Host distribution/version, VM resources and persistent volumes<br>Development operational lead | Before staging deployment. Approved host specification and available capacity/storage paths |
| Container registry and image promotion/rollback access<br>Development technical lead | Before first staging build promotion. Repository, image-pinning, operator access and rollback procedure |
| Operator accounts, secrets location and initial administrator bootstrap<br>Development operational lead | Before staging sign-in. Reverified before production. Access ownership and controlled bootstrap procedure. No secret values in the register |
| Internal DNS name, ingress/VPN rules and HTTPS certificate lifecycle<br>Development operational lead | Before staging integration and before pilot. Approved FQDN, routes, network restrictions and renewal ownership |
| Okta issuer, Web Application, callback/logout URLs and assignments<br>Organisational identity owner | Before real-Okta staging acceptance. Validated non-secret configuration references and assigned test identities |
| Session policy and offboarding/revocation window<br>Service owner with identity owner | Policy before relevant middleware build. Real process before pilot. Selected idle/absolute/revocation rules and accountable process owner |
| Backups, point-in-time recovery and restore of the central PostgreSQL 17 instance<br>Database service owner, with the development operational lead | Before pilot. Evidence that the central service meets the confirmed RPO/RTO, with a restore-test record (OI-11, DEC-31.5). The development operational lead replays access-administration events from the off-host security log before the service opens again (DEC-28.5, refer to 04-non-functional-and-operations, OPS-03). (revised 2026-12-02, DEC-31) Superseded by DEC-31.5: "Backup target, recoverable point monitoring and restore access / Development operational lead / Before pilot. Off-host recovery point and executed restore result against confirmed RPO/RTO." |
| Central PostgreSQL 17 instance: roles and extensions (OI-12), connections and `LISTEN/NOTIFY` (OI-13), maintenance windows, upgrade policy, monitoring access and network/TLS rules (OI-14)<br>Database service owner | Due gate: to record. Confirmed roles, extensions, connection limits and network rules. No credentials in the register (added 2026-12-02, DEC-31) |
| Observed holiday/Christmas closure dates and incident-clock rules<br>Service owner | Before support-calendar monitoring is accepted. Annual calendar source, timezone and incident-clock agreement |
| Business/audit/export/log retention and withdrawal handling<br>Information owner | GI-02 policy before Increment 2. Production retention before pilot. Approved data-class retention/disclosure rules |
| Availability exclusions, browser/accessibility scope and performance test conditions<br>Service owner | Before release acceptance testing. Selected targets and the actual measurement method |

## 8 Review disposition (v1.11 section 38)

This section tracks all 44 supplied findings. Only the ten explicitly rated High are labelled High. The review did not supply ratings for the remaining findings. "Corrected" means document wording or traceability corrected, not a tested application fix. Proposed amendments remain unapproved.

Section 8.5 records the separate independent review of 2026-12-02 (55 findings). (added 2026-12-02, DEC-28) Section 8.6 records the re-check of that review. (added 2026-12-02, DEC-29)

The "References" column gives the new location of each referenced ID (document + ID). Old section references are replaced by the document and heading. Notes marked "2026-12-02" record the effect of DEC-15–DEC-26. The disposition text itself is unchanged.

### 8.1 Gaps and inconsistencies

| Finding | Disposition | Change or retained boundary | References (document + ID) |
| :---- | :---- | :---- | :---- |
| GI-01 · High | Decision required | Team-only operational access and team entry proposed. Assignment/transfer rules explicit. | 03-access-control, AC-17, AC-18. 07, DEC-01 |
| GI-02 · High | Decision required | Risk editing already exists. Add controlled withdrawal/correction and protected revisions. | 01-work-management, PUB-01–PUB-03. 07, DEC-02 |
| GI-03 | Optional amendment | Owner/administrator-only management is confirmed. Limited responsible-person editing needs approval. | 01-work-management, OPT-01. 07, DEC-12 |
| GI-04 | Decision required | Define closed/archived task write locks and explicit restore/correction exceptions. | 01-work-management, LIF-01, LIF-02. 07, DEC-04 |
| GI-05 | Proposed remediation | Suspend first. Expose orphaned ownership and no-active-assignee work separately. | 01-work-management, ON-02, ON-03. 04-non-functional-and-operations, OPS-02 |
| GI-06 | New scope proposed | Atomic task activity, safe historical labels and administrator audit. No analytics expansion. | 01-work-management, ACT-01. 07, DEC-05 |
| GI-07 | Optional amendment | Creator-owner is confirmed. Administrator-selected initial owner remains optional. | 01-work-management, OPT-02. 07, DEC-13 |
| GI-08 | Decision required | Corrections retain publication time. After withdrawal, the remaining published update applies. | 01-work-management, PUB-02. 07, DEC-02 |
| GI-09 | Scope clarified | Reader-specific totals are correct. Label scope without revealing hidden counts. | 03-access-control, D-03.P. ARCHITECTURE.md, POL-03 |
| GI-10 | Editorial correction | Explicit metric/performance bases. Mixed clauses separated in build assertions. | 02-reporting, M-06, M-08. 04-non-functional-and-operations, Operating targets and recovery. 06-delivery-and-acceptance, TEST-01 (acceptance catalogue) |
| GI-11 | Editorial correction | Add truthful v1.10/v1.11 revision and decision ledger. No invented approvals. | 07, section 9 (revision ledger). Build pack decisions.json (DOC-01) |
| GI-12 | Editorial correction | Use responsible team, distinct from person assignments. | 01-work-management, KB-02. 00-overview, glossary |

### 8.2 Scope and usability

| Finding | Disposition | Change or retained boundary | References (document + ID) |
| :---- | :---- | :---- | :---- |
| SU-01 · High | New scope proposed | Permission-scoped title/ID project/task search using PostgreSQL. | 01-work-management, FND-01. 07, DEC-03. 2026-12-02: readable task ID format set by DEC-26 |
| SU-02 · High | New scope proposed | Fixed My tasks across allowed work. No saved personal views. | 01-work-management, MY-01. 07, DEC-03 |
| SU-03 · High | New scope proposed | In-app assignment/comment/state notifications. Current-scope unread counts. | 01-work-management, NT-01–NT-03. 07, DEC-03. 2026-12-02: NT-03 revised by DEC-17 (live delivery, RT-04) |
| SU-04 | New scope proposed | Assignment/project/origin/team/text board filters with scoped options/totals. | 01-work-management, KX-03. 07, DEC-03. 2026-12-02: custom-field filters proposed in CF-13 |
| SU-05 | Default replacement | Stable state-entry order. Comments do not reorder. No implicit task priority/rank. | 01-work-management, KX-04. 07, DEC-04. 2026-12-02: KX-04 revised by DEC-23 (manual card order per board). OI-03 closed |
| SU-06 | Default proposed | Recent Done display with older access. Reversible selected Done archive. | 01-work-management, KX-05, BK-01 |
| SU-07 | Confirmed policy retained | Viewer-first remains. Explain onboarding and offer audited local promotion. | 03-access-control, AC-01. 01-work-management, ON-01 |
| SU-08 | Planning correction | All three dashboards, four reports, two PDF modes and CSV map to increments. | 06-delivery-and-acceptance, Implementation sequence and decision gate. 07, DEC-14 |
| SU-09 | New scope proposed | Bounded selected-task team/assignee/archive batches, atomic validation. | 01-work-management, BK-01, BK-02. 07, DEC-05 |
| SU-10 | Boundary retained | Owner writes project-level blocker context. No automatic task-detail disclosure. | 01-work-management, PUB-04. 03-access-control, AC-02 |

### 8.3 Technical and security

| Finding | Disposition | Change or retained boundary | References (document + ID) |
| :---- | :---- | :---- | :---- |
| TS-01 · High | Engineering gate | Explicit validated issuer/subject only. Library lookup/create paths and unique constraint. | ARCHITECTURE.md, ID-01. 07, DEC-06. 2026-12-02: the library is now Authlib (P, DEC-15) |
| TS-02 · High | Engineering gate | Same-image worker, durable queue, budgets, crash recovery and private temporary outputs. | ARCHITECTURE.md, JOB-01–JOB-04. 07, DEC-08 |
| TS-03 · High | Engineering gate | One explicit-actor policy boundary before counts/pagination. Prohibit bypass. | ARCHITECTURE.md, POL-01, POL-02. 07, DEC-07. 2026-12-02: live events also pass this boundary (03-access-control, AC-27) |
| TS-04 | Engineering proposal | Patched renderer, trusted escaped templates, denied arbitrary fetching and resource limits. | ARCHITECTURE.md, JOB-05. 07, DEC-08 |
| TS-05 | Default replacement | Narrow workflow/scope revisions allow unrelated detail edits to coexist. | ARCHITECTURE.md, CON-01. 07, DEC-05 |
| TS-06 | Implementation specified | Two server clocks. Background requests never renew idle activity. | 04-non-functional-and-operations, SES-01 (policy). ARCHITECTURE.md, SES-01 (implementation). 07, DEC-09. 2026-12-02: live traffic also never renews idle activity (RT-05) |
| TS-07 | Storage clarified | Temporary 60-minute private handoff proposed. No permanent export-history feature. | ARCHITECTURE.md, JOB-03, JOB-04. 07, DEC-08. 2026-12-02: the files are stored in PostgreSQL (DEC-29.2) |
| TS-08 | Tradeoff clarified | RTO and availability are separate. Preserve confirmed recovery. Decide SLO tradeoff. | 04-non-functional-and-operations, OPS-01. 07, DEC-11 |
| TS-09 | Operational decision | Name operator and revocation window. Local suspension remains necessary. | 04-non-functional-and-operations, OPS-02. 07, DEC-09. Refer to OI-04 |
| TS-10 | Simplification proposed | No initial report-result cache. Benchmark before claiming performance. | ARCHITECTURE.md, POL-03. 02-reporting, RP-07 |
| TS-11 | Source refreshed | 26.04 proposed for new fallback hosts. Supported organisational standard takes priority. | ARCHITECTURE.md, Linux deployment and maintenance. 00-overview, reference [34] |
| TS-12 | Policy refreshed | Track actual support dates and annual policy. No automatic unreleased upgrade. | ARCHITECTURE.md, Version and maintenance policy. 00-overview, reference [33]. 2026-12-02: [33] is withdrawn by DEC-15 (Django-specific). The policy principle stays and applies to the new stack |
| TS-13 | Engineering proposal | Enforced CSP and eval-free HTMX conventions before UI implementation. | ARCHITECTURE.md, CSP-01. 07, DEC-07. 2026-12-02: DEC-15 supersedes HTMX. CSP-01 applies to the React front end |

### 8.4 Developer readiness

| Finding | Disposition | Change or retained boundary | References (document + ID) |
| :---- | :---- | :---- | :---- |
| DR-01 · High | Decision gate added | Adopt Increment 2 prerequisites explicitly. P is not approval. | 06-delivery-and-acceptance, GATE-I2. 07, section 4 (DEC register) (revised 2026-12-02, R-053) |
| DR-02 · High | Engineering gate | Dev-only genuine OIDC and clean-checkout proof. Production rejects development mode. | ARCHITECTURE.md, LOCAL-01, LOCAL-02. 07, DEC-06 |
| DR-03 | Consolidated | Canonical permission catalogue. Other prose references it. | 03-access-control, AC-01–AC-22. ARCHITECTURE.md, POL-01 |
| DR-04 | Interaction proposed | Board, create form, task detail, narrow screens, paging and conflicts specified. | 01-work-management, KX-01–KX-09 (Daily Kanban interaction contract) |
| DR-05 | Terminology clarified | Separate Active lifecycle, unarchived records, enabled profiles and active load. | 00-overview, glossary |
| DR-06 | Catalogue supplied | Split legacy parents into atomic cases. Preserve basis and Not run evidence. | 06-delivery-and-acceptance, TEST-01. Build pack |
| DR-07 | Build pack supplied | Versioned Markdown/JSON by area with source map and canonical policy. | 06-delivery-and-acceptance, DOC-01. Build pack |
| DR-08 | Ownership register added | Accountable roles and due gates. Actual names/dates still Open. | 07, section 7 (deployment responsibilities). Build pack deployment-inputs.json |
| DR-09 | Fixtures specified | Small CI and separate full-volume fixtures with deterministic boundaries. | 06-delivery-and-acceptance, FIX-01–FIX-03. Build pack fixtures.json |

### 8.5 Independent review (GPT-6.2 Sol, 2026-12-02)

(added 2026-12-02, DEC-28)

An independent review of the document set (GPT-6.2 Sol, 2026-12-02) raised 55 findings, R-001–R-055: 15 High, 37 Medium and 3 Low. This review is separate from the 44-finding review in sections 8.1–8.4. Raw findings: `work/openai-review-raw.md`.

The findings were triaged in `work/openai-review-triage.md`. The triage agreed with 48 findings, proposed a simpler fix for 6 and disagreed with 1 (R-032, recorded as accepted risk AR-01). Seven findings needed a decision. The requester accepted every triage recommendation on 2026-12-02, including the simpler fixes and the decisions (DEC-28). Where the triage and the raw recommendation differ, the triage applies.

The findings were applied in version 0.3 of the requirement documents and in ARCHITECTURE.md v0.5. Each change is marked "(revised 2026-12-02, R-nnn)" or "(added 2026-12-02, R-nnn)" in the owning document. "Applied" means that document wording changed. It does not mean that an application fix was tested. No other approval is recorded.

| Owning document | Findings applied there |
|---|---|
| 00-overview and 07-decision-register | DEC-28 (R-007, R-011, R-012, R-016, R-030, R-032, R-043), AR-01 (R-032), R-045 (OI-05 scope), R-053, R-055 |
| 01-work-management | R-007, R-008, R-014, R-021, R-022, R-024, R-026, R-027, R-030, R-045, R-048, R-049, R-051 |
| 02-reporting | R-011, R-016, R-028, R-029, R-031, R-034, R-048, R-049, R-052 |
| 03-access-control | R-001–R-006, R-008, R-009, R-014, R-031, R-036, R-047, R-053 |
| 04-non-functional-and-operations | R-012, R-013, R-033, R-035, R-039–R-043 |
| 06-delivery-and-acceptance | R-011, R-042, R-044–R-047, R-055 |
| ARCHITECTURE.md and ADRs | R-001–R-006, R-009, R-010, R-015, R-017–R-020, R-022, R-023, R-025, R-027, R-033, R-035, R-037–R-040, R-043, R-050, R-054 |

### 8.6 Re-check of the independent review (2026-12-02)

(added 2026-12-02, DEC-29)

The same reviewer (GPT-6.2 Sol) re-checked version 0.3 on 2026-12-02. Raw output: `work/openai-recheck-raw.md`. Triage: `work/openai-recheck-triage.md`.

The re-check was a document review. No application tests were run.

The overall verdict of the re-check was "not ready for GATE-I2 decision approval". The verdicts on the 55 original findings were:

| Verdict | Count | Findings |
|---|---|---|
| Resolved | 17 | — |
| Resolved differently, acceptable | 4 | R-007, R-015, R-025, R-032 |
| Partly resolved | 32 | — |
| Resolved differently, not acceptable | 2 | R-003, R-033 |

The re-check also raised 22 new problems, N-001–N-022. Seven are High: N-001, N-002, N-003, N-005, N-007, N-008 and N-017.

The requester approved the triage in full on 2026-12-02. The decision is DEC-29 (section 5.8). Two simplifications remove groups of findings. S1 (invalidation-only live events, DEC-29.1) removes R-001, R-002, R-005, N-003, N-005, N-022 and most of N-004. S2 (export files in PostgreSQL, DEC-29.2) removes N-007, N-008 and most of R-018 and R-019. DEC-29.3–DEC-29.6 fix N-001 and R-003, N-002, N-017 and R-033.

**External document review is closed (DEC-29.7).** The remaining implementation-detail items are tracked engineering items for the foundation spike and the acceptance tests: R-017, R-021, R-022, R-023, R-034, R-038, N-004, N-006 and N-009. The list is in ARCHITECTURE.md Draft v0.6, "Engineering items for the foundation spike".

The changes are in version 0.4 of the requirement documents and in ARCHITECTURE.md Draft v0.6. Each change is marked "(revised 2026-12-02, N-nnn, DEC-29)", "(revised 2026-12-02, R-nnn, DEC-29)" or "(added …)" in the owning document. "Applied" means that document wording changed. It does not mean that an application fix was tested.

| Owning document | Items assigned there |
|---|---|
| 00-overview and 07-decision-register | DEC-29, OI-09, OI-10, this record, R-045 (DEC-26 row), R-050 (DEC-19 interpretation note), N-019 (DEC-08 milestones) |
| 01-work-management | DEC-29.1 (RT-02, RT-03, RT-07), N-014, N-015, R-008, R-049, R-050 |
| 02-reporting | N-016, N-020, R-011, DEC-29.2 (EX-02) |
| 03-access-control | DEC-29.1, DEC-29.3 (AC-27), DEC-29.5 (AC-29), N-003, N-013, N-014, R-006, R-030, revised access tests |
| 04-non-functional-and-operations | DEC-29.6 (OPS-03), N-010, N-011, R-013, R-036, R-037 |
| 06-delivery-and-acceptance | N-010, N-011, N-012, N-013, N-018, N-019, N-021, AT-62–AT-66 |
| ARCHITECTURE.md and ADR-0008 | DEC-29.1–DEC-29.7, N-009, N-018, N-019, R-014, R-050, OI-10 (question 9) |

## 9 Revision ledger (v1.11 section 38)

| Version / date | Change and approval state |
| :---- | :---- |
| 1.10 · 13 Nov 2026 | Verified baseline: confirmed lifecycle labels, five attention indicators and dashboard presentation. Detailed layouts/fields/defaults retained their stated basis. Source SHA-256: 5cef36bda419bba31420c2e500c917e0b7b1e05c82e3afdfd0273690570cacbe. |
| 1.11 · 13 Nov 2026 | 44-finding remediation:<br>- canonical permissions<br>- Kanban and personal-work proposals<br>- publication/lifecycle proposals<br>- identity/worker/policy/CSP contracts<br>- updated support guidance<br>- decision/deployment registers, fixtures and atomic build handover.<br>Existing C decisions preserved. New P/O choices and implementation evidence remain pending. |
| Split set 0.1 · 2 Dec 2026 | Split v1.11 into 00-overview, 01-work-management, 02-reporting, 03-access-control, 04-non-functional-and-operations, 06-delivery-and-acceptance, 07-decision-register and ARCHITECTURE.md v0.3 with docs/adr/. Recorded DEC-15–DEC-19 as selected by the requester on 2026-12-02. Approver name: to record. Added open items OI-01–OI-08. Added CF-01–CF-14, RCF-01–RCF-06, RT-01–RT-07, AC-23–AC-27 and new acceptance tests from AT-54. CF-01–CF-03 and RT-01 are C. All other new rules are P. Withdrew the Django/HTMX sources and added sources [35]–[42]. Existing IDs and C/P/O markers preserved. No other approvals recorded. Implementation evidence remains pending. Markdown source file (spec-v1.11.md) SHA-256: d986c71bdbcdd88a04c8892bf5fecaceaa7a70198faa1f226ab048e385f6b632. |
| Split set 0.2 · 2 Dec 2026 | Recorded DEC-20–DEC-27 (DEC-27: accepted detail defaults) as selected by the requester on 2026-12-02. Approver name: to record. Closed OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08. Extended OI-05. ADR-0000 accepted as build (DEC-20). Added the manual RAG rating (DEC-22), manual card order per board (DEC-23), temporary board Sort by (DEC-24), no migration (DEC-25) and display IDs (DEC-26). DEC-22 supersedes DASH-01, DB-03, AT-47 and the related report wording in part. DEC-23 supersedes KX-04 ordering. Added PR-05, KX-10, KX-11, CF-15, M-09 and acceptance tests AT-91–AT-99 (all P). Existing IDs and C/P/O markers preserved. No other approvals recorded. Implementation evidence remains pending. |
| Split set 0.3 · 2 Dec 2026 | Applied the independent review (GPT-6.2 Sol, 2026-12-02, 55 findings R-001–R-055) as triaged in work/openai-review-triage.md. The requester accepted every triage recommendation on 2026-12-02. Recorded DEC-28 (seven parts) as selected by the requester on 2026-12-02. Approver name: to record. Recorded accepted risk AR-01 (R-032, DEC-28.4). Withdrew RP-08 (DEC-28.7). Added LIF-03, D-06, CF-16, CF-17, RCF-07, EX-02, RP-09, AC-28, AC-29, OPS-03, OPS-04 and acceptance tests AT-100–AT-139 (all P). ARCHITECTURE.md moved to v0.5. Revised OI-05: removed the clauses accepted by DEC-27 and added the new P rules. Corrected stale pointers (R-053) and the DEC-04 option text (R-055). Existing IDs and C/P/O markers preserved. No other approvals recorded. Implementation evidence remains pending. |
| Split set 0.4 · 2 Dec 2026 | Applied the re-check of the independent review (GPT-6.2 Sol, 2026-12-02) as triaged in work/openai-recheck-triage.md. The requester approved the triage in full on 2026-12-02. Recorded DEC-29 (seven parts) as selected by the requester on 2026-12-02. Approver name: to record. Live events became invalidation-only (DEC-29.1). Export files moved to PostgreSQL (DEC-29.2). External document review closed (DEC-29.7). Added open items OI-09 and OI-10. Revised the DEC-08 milestones (N-019), the DEC-26 prefix wording (R-045) and the DEC-19 interpretation (R-050). ARCHITECTURE.md moved to Draft v0.6. Existing IDs and C/P/O markers preserved. No other approvals recorded. Implementation evidence remains pending. |
| Split set 0.5 · 2 Dec 2026 | Recorded DEC-30 (two parts) as accepted by the requester on 2026-12-02. Approver name: to record. DEC-30.1 adds the High findings R-001–R-015, N-001, N-002, N-005, N-007, N-008 and N-017 to GATE-I2 (closes OI-09). DEC-30.2 drops Redis. PostgreSQL `LISTEN/NOTIFY` is the live-event fan-out (closes OI-10). GATE-I2 (C) revised, with the old text kept. The Redis rules in 04, 06 and ADR-0008 superseded. ARCHITECTURE.md moved to Draft v0.7. Existing IDs and C/P/O markers preserved. No other approvals recorded. Implementation evidence remains pending. |
| Split set 0.6 · 2 Dec 2026 | Recorded DEC-31 (five parts) as decided by the requester on 2026-12-02. Approver name: to record. DEC-31.1 selects DEC-01–DEC-14. OPT-01 (DEC-12) and OPT-02 (DEC-13) are not adopted. DEC-31.3 closes OI-04 (no Okta API service app). DEC-31.4 closes OI-05 (detail rules approved). DEC-31.5 moves development and production to an existing, centrally managed PostgreSQL 17 instance. Added open items OI-11–OI-14. The C / P markers in the other documents do not change in this version. A separate packet applies them. ARCHITECTURE.md moved to Draft v0.8. Existing IDs preserved. No other approvals recorded. Implementation evidence remains pending. |

P: Future approval entries record the affected requirement and decision IDs, selected option, actual approver, date, rationale and superseded rule. No earlier decision dates or approvals are reconstructed.

## 10 Changes from specification v1.11

| What | Came from (v1.11) | Change |
|---|---|---|
| Decision table | Section 18 | Moved here. "Maintainer and stack" row revised for DEC-15, with the old text in a Superseded note. "Section 16", "section 19" and "Section 37" references replaced by document + heading |
| Closing P paragraph on DEC-01–DEC-14 | Section 18 | Moved here unchanged |
| AT-31–AT-37 | Section 18 | Not here. They are in 06-delivery-and-acceptance |
| GATE-I2, GATE-I2.P, gate paragraph, High-finding table | Section 37 | High-finding table moved here unchanged. Added a 2026-12-02 note on the stack change. GATE-I2, GATE-I2.P and the gate paragraph are in 06-delivery-and-acceptance (canonical) (revised 2026-12-02, R-053) |
| DEC-01–DEC-14 | Section 37 | Moved here unchanged. Added a status line and a column with the new location of the affected IDs |
| Deployment responsibilities | Section 37 | Moved here unchanged |
| FIX-01–FIX-03, TEST-01, DOC-01 | Section 37 | Not here. They are in 06-delivery-and-acceptance |
| 44 finding dispositions | Section 38 | Moved here. Disposition text unchanged. References updated from section numbers to document + ID. 2026-12-02 notes added to SU-03, SU-04, TS-01, TS-03, TS-06, TS-12 and TS-13 |
| Revision ledger | Section 38 | Moved here. Added the "Split set 0.1" row |
| DEC-15–DEC-19 | — | Added (C, selected by the requester 2026-12-02, approver to record), with superseded rule text for DEC-15 and DEC-17 |
| OI-01–OI-08 | — | Added (O) |
| DEC-20–DEC-26 | — | Added in version 0.2 (C, selected by the requester 2026-12-02, approver to record), with a Closes column, record fields and superseded rule text for DEC-22 (DASH-01 and related wording) and DEC-23 (KX-04) |
| OI-01, OI-02, OI-03, OI-06, OI-07, OI-08 | — | Closed in version 0.2 by DEC-25, DEC-22, DEC-23, DEC-21, DEC-26 and DEC-20. Status column added. Original text kept as history |
| OI-05 | — | Extended in version 0.2 to PR-05, KX-10, KX-11, CF-15, M-09, AT-91–AT-99 and the architecture's rank and sort design (DEC-22–DEC-24) |
| DEC-03, DEC-04 location column. SU-01, SU-05 references | — | 2026-12-02 notes added for DEC-26 and DEC-23 |
| Revision ledger | — | Added the "Split set 0.2" row |
| Version line, section 1 | — | Version 0.3: decision range DEC-15–DEC-28, independent review. Section 1 now says that GATE-I2 is in 06-delivery-and-acceptance (R-053) and lists the accepted risks |
| DEC-28 | — | Added in version 0.3 (section 5.6, C, selected by the requester 2026-12-02, approver to record), with record fields and superseded text for RP-08 and the RT-06 hint (DEC-28.7) |
| Accepted risks, AR-01 | — | Added in version 0.3 (section 5.7, R-032, DEC-28.4) |
| OI-05 | — | Revised in version 0.3: the clauses accepted by DEC-27 removed, the new P rules and AT-100–AT-139 added, with proposed due gates (R-045, DEC-28) |
| DEC-04 recommended choice | — | Version 0.3: superseded "stable entry-time order" removed from the option. It points to DEC-23. The old text is kept in the location column (R-055) |
| DEC-15 and DEC-27 record fields | — | Version 0.3: DEC-15 reference range corrected to [5]–[9], [10] kept (R-053). DEC-27 affected IDs extended (R-045) |
| Deployment responsibilities, restore row | — | Version 0.3: post-restore access replay (R-012, DEC-28.5) |
| Section 8 introduction, DR-01 references, section 8.5 | — | Version 0.3: DR-01 points to 06-delivery-and-acceptance for GATE-I2 (R-053). Section 8.5 records the independent review and where each finding was applied |
| Revision ledger | — | Added the "Split set 0.3" row |
| Version line, section 1 | — | Version 0.4: decision range DEC-15–DEC-29. Section 1 lists the record of the review re-check (DEC-29) |
| Section 3 | — | Version 0.4: note that points to OI-09 for the High findings of the independent review (DEC-29) |
| DEC-08 recommended choice | — | Version 0.4: export files in PostgreSQL (DEC-29.2) and three export milestones (N-019). Old option text kept in the location column |
| DEC-19 | — | Version 0.4: interpretation note after the record fields (R-050) |
| DEC-26 | — | Version 0.4: `P-` and `RI-` prefixes stated as C by DEC-27. Old text kept in the row (R-045) |
| DEC-29 | — | Added in version 0.4 (section 5.8, C, selected by the requester 2026-12-02, approver to record), with record fields and the replaced P rules |
| OI-05, OI-09, OI-10 | — | Version 0.4: OI-05 states the DEC-08 milestones and the DEC-29 scope (N-019). OI-09 (High findings and GATE-I2) and OI-10 (Redis) added (O) |
| TS-07 references, section 8 introduction, section 8.6 | — | Version 0.4: TS-07 note for DEC-29.2. Section 8.6 records the re-check, its verdict counts, the triage and the closure of external review (DEC-29.7) |
| Revision ledger | — | Added the "Split set 0.4" row |
| Version line, section 1, section 5 heading | — | Version 0.5: decision range DEC-15–DEC-30 (DEC-30) |
| Section 3 | — | Version 0.5: the note on the High findings of the independent review and its re-check now records DEC-30.1. Old text kept in a "Superseded by DEC-30" note |
| DEC-30 | — | Added in version 0.5 (section 5.9, C, accepted by the requester 2026-12-02, approver to record), with record fields and the superseded rule text |
| OI-09, OI-10 | — | Version 0.5: closed by DEC-30.1 and DEC-30.2. Original text kept as history |
| Revision ledger | — | Added the "Split set 0.5" row |
| DEC-31 and DEC-01–DEC-14 status | — | Version 0.6: section 5.10 records DEC-31. Section 1 and section 4 record DEC-31.1, with the old text in "Superseded by DEC-31" notes. The C / P markers in the other documents follow in a separate packet |
| OI-04, OI-05, OI-11–OI-14, section 7 | — | Version 0.6: OI-04 and OI-05 closed. OI-11–OI-14 added. Section 7 names the central database service (DEC-31.5) |
| Revision ledger | — | Added the "Split set 0.6" row |

### 10.1 STE-based (advisory) language pass, 2026-12-02

This pass changed the form of the text only. It did not change content, IDs, status markers (C/P/O), revision markers, headings or table columns. The output is **STE-based (advisory), not STE-compliant** (ASD-STE100 Issue 9).

**Level and mode:** advisory level. Checker mode `descriptive` (25 words at most for each sentence). The P instructions in section 2 and section 4 stay imperative. They were judged by hand as procedural text.

**Checker counts** (`ste_check.py --mode descriptive`, shared `--tn` list from the STE brief):

| Checker result | Before | After (body, without section 10.1) |
|---|---|---|
| Errors | 86 | 14 |
| Review findings | 155 | 127 |

Accepted errors after the pass:

- 7 semicolon errors (8.1) are inside quoted superseded text (DEC-08 option text, KX-01, KX-09, NT-03, DEC-22 quote, DASH-01, KX-04). Quoted text is a historical quotation and stays unchanged.
- 5 length errors are vertical lists in table cells (DEC-04, DEC-18, OI-05 two times, revision ledger 1.11). The checker counts a `<br>` list as one sentence. Each list item has 25 words or fewer.
- 1 length error is the OI-05 "Related IDs" cell. It is a list of IDs, not a sentence.
- 1 complex passive (3.4) is in the closed item OI-01. Closed open items keep their original text as history (section 6).

Most remaining review findings are descriptive passives where the agent is the system or is not known (for example "is refused", "are stored"). Other review findings are "-ing" words in labels and column headings (for example "Engineering gate", "Owning document", "02-reporting").

**Kept technical nouns and verbs** (in addition to the brief's list): High finding, triage, disposition, milestone, staging, pilot, bytea, RAG, HTMX, Django, Gunicorn, Monday.com, GPT-6.2 Sol, "awaiting decision" and "to record" (status labels), "per" (dictionary information only), "callback/logout URLs" (Okta configuration labels).

**Deliberate deviations:**

- British spelling stays (organisation, behaviour, authorised, licence, catalogue, labelled, coloured), because the requester's organisation uses British English.
- Quoted superseded text, quoted original text and quoted review wording are not rewritten.
- The text of the closed open items OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08 is not rewritten, because section 6 keeps it as history. Thus OI-01 "must be imported", OI-03 "Recommend reconsidering" and OI-08 "Build vs buy" stay.
- Sections 8.1–8.4 (finding dispositions) and the section 3 evidence table received structural changes only. Semicolons became full stops, "admin" became "administrator", and the GI-08 phrasal verb "falls back to" became "After withdrawal, the remaining published update applies." Thus "disposition text unchanged" (section 8) and "moved here unchanged" (section 10) are true for the content, not for the punctuation.
- Cross-references "see X" became "refer to X". "Demonstrate local login" (DEC-06) became "sign-in", to use one term.

**Changed C statements** (the approver must check these):

| ID | Before | After |
|---|---|---|
| Section 2, Hosting and access | C: Docker Compose on Linux; access only through the organisational network/VPN. | C: Docker Compose on Linux. Access only through the organisational network/VPN. |
| Section 2, Scale and recovery | C: 50 contributors, 200–300 readers; 20–30 active users combined. RPO 24 elapsed hours; RTO four business hours under the support calendar (see 04-non-functional-and-operations, Operating targets and recovery). | C: 50 contributors, 200–300 readers. 20–30 active users combined. RPO 24 elapsed hours. RTO four business hours under the support calendar (refer to 04-non-functional-and-operations, Operating targets and recovery). |
| Section 2, Product and information policy | C: Viewer scope and local Contributor assignment (see 03-access-control, Audience and role decisions). | C: Viewer scope and local Contributor assignment (refer to 03-access-control, Audience and role decisions). |
| DEC-15 | Accepted cost: administration screens must be built (no Django admin), and the team maintains a TypeScript front end and its build toolchain | Accepted cost: the team must build administration screens (no Django admin), and the team maintains a TypeScript front end and its build toolchain |
| DEC-16 | Custom fields can be attached to **projects, tasks and risks/issues**. | **Projects, tasks and risks/issues** can have custom fields. |
| DEC-18 | Not in the first release: calendar, timeline/Gantt and other view types, automations, formula and relation fields, task dependencies, file attachments, recurring items, time tracking, forms, email notifications, a PWA, saved personal views (already C out of scope) and Monday.com import | The same twelve items as a vertical list in the cell, in the same order and with the same words |
| DEC-20 | No build-vs-buy evaluation. | No build-or-buy evaluation. |
| DEC-24 | Clearing the sort returns the manual order. | When a user clears the sort, the manual order returns. |
| DEC-27 (3) | Portfolio viewers see the current RAG rating, reason, date and who set it; full RAG history is for the owner and administrators. | Portfolio viewers see the current RAG rating, reason, date and who set it. Full RAG history is for the owner and administrators. |
| DEC-28.2 | A request above it is refused with a clear message that suggests narrower filters. | A request for more than this maximum is refused with a clear message that suggests narrower filters. |
| DEC-28.5 | The development operational lead replays access-administration events from the off-host security log before reopening. | The development operational lead replays access-administration events from the off-host security log before the service opens again. |

**Modals and meanings to check:** the source has no weak modals (should, may, might, would, could, shall). These rewrites contain an interpretation:

- DEC-15: the actor "the team" comes from the same decision ("built and maintained by the internal team").
- DEC-24: the actor "a user" is added for "Clearing the sort".
- DEC-28.5 and the section 7 restore row: "reopening" is read as "the service opens again".
- GI-08: "falls back to remaining published update" is read as "After withdrawal, the remaining published update applies."
- Section 7: "must be supplied" became "It is necessary to supply". The obligation stays. The source names no actor.
- OI-05: "Proposed due gates follow the increments" became "agree with the increments".
- Section 3: "have not been run" became "are not run yet".
