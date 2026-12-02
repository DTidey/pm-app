# Delivery and Acceptance

| | |
|---|---|
| **Document** | 06-delivery-and-acceptance.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.2 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-26) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Development lead |

## 1. About this document

This document defines how the first release is delivered and how it is accepted. It contains:

- the Increment 2 decision gate (GATE-I2) and the seven proposed increments
- the first usable slice
- development and handover requirements (DEV-01–DEV-04)
- fixtures and test handover (FIX-01–FIX-03, TEST-01, DOC-01)
- every acceptance test that is not an access test (AT-01–AT-13, AT-25–AT-37, AT-40, AT-42, AT-44–AT-69, AT-93–AT-99)
- an index of all acceptance tests, including the access tests that live in 03-access-control.

The requirement-status legend (C confirmed, P proposed, O open) is in 00-overview. Decisions DEC-01–DEC-26 and open items OI-01–OI-08 are in 07-decision-register. OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08 are closed by DEC-20–DEC-26. (revised 2026-12-02, DEC-20–DEC-26) The architecture is ARCHITECTURE.md (document number 05).

All acceptance tests in this document describe future verification. No test has been run on an application. Every application case has the execution state **Not run** (see TEST-01).

## 2. Proposed implementation sequence and decision gate

### 2.1 Increment 2 gate

**GATE-I2  C.** Settle all ten High review findings before Increment 2 begins. P: 07-decision-register (High findings) defines decision/evidence requirements. Report architecture is agreed early; full report templates and outputs are delivered in later increments. All seven increments belong to the proposed first release.

The v1.11 decision-register wording of the same gate is also retained: "All ten High findings must be settled before Increment 2. The new proposals below have no recorded approval yet; application checks are planned and have not been run."

**GATE-I2.P  P.** Passing requires an approved option or explicit approved deferral for each High finding; an adopted Increment 2 default set; and recorded foundation evidence for issuer/subject identity, direct-request non-disclosure and a second developer's clean-checkout sign-in. A deferral needs an owner, reason, impact and replacement gate; it is not automatic acceptance.

The clean-checkout sign-in evidence is the demonstration that LOCAL-02 requires before Increment 2 (see ARCHITECTURE.md, LOCAL-01 and LOCAL-02). AT-40 verifies the related handover outcome.

P: Approve export topology, limit strategy and failure boundaries with representative feasibility evidence before Increment 2. Approve numeric resource budgets before Increment 6 and prove full capacity/recovery before its release. Later production inputs may remain Open with owners and due gates. A recommendation copied into this document does not close a finding.

### 2.2 Decision prerequisites for the new scope

Decisions DEC-15–DEC-18 are confirmed (C). Their detail rules are proposals (P) and need approval under OI-05 (see 07-decision-register). The due gates below are proposals.

- P: The real-time rules RT-02–RT-07 (01-work-management) and AC-27 (03-access-control) must be approved before Increment 2 begins.
- P: The configurable-field rules CF-04–CF-14 (01-work-management) and AC-23–AC-26 (03-access-control) must be approved before Increment 3 begins.
- P: The field-reporting rules RCF-01–RCF-06 (02-reporting) must be approved before Increment 5 begins.
- P: RCF-06 also needs the answer to OI-02 before Increment 5 begins. Closed 2026-12-02: DEC-22 answers OI-02, and RCF-06 is revised in 02-reporting. (revised 2026-12-02, DEC-22)

Decisions DEC-20–DEC-26 are confirmed (C). Their detail rules are proposals (P). OI-05 now also covers PR-05, KX-10, KX-11, CF-15, M-09 and AT-91–AT-99. The due gates below are proposals. (added 2026-12-02, DEC-20–DEC-26)

- P: The manual order and board sort rules KX-04 (revised), KX-10 and KX-11 (01-work-management) must be approved before Increment 2 begins.
- P: The custom field sort rule CF-15 (01-work-management) must be approved before Increment 3 begins.
- P: The RAG rule PR-05 (01-work-management) and the section 2.6 notes in 03-access-control must be approved before Increment 4 begins.
- P: The RAG reporting rule M-09 (02-reporting) must be approved before Increment 5 begins.

### 2.3 Increment sequence

The sequence is P. Increments 1–4 are revised for DEC-15–DEC-18. Increments 5–6 are revised for DEC-16. Text added on 2026-12-02 is marked "Added". Text that a decision replaces is kept in a "Superseded" note.

| Increment · P sequence | Deliverable and verification focus |
| :---- | :---- |
| 1 · Executable foundation | Compose stack: FastAPI application (API and worker processes from one image), React front end with its TypeScript build, PostgreSQL, Redis (real-time pub/sub only) and Dex as the development-only OIDC provider (LOCAL-01). Persistent model; Okta adapter; explicit administrator bootstrap; canonical authorization selectors; small fixture. Added: the UI uses only the documented, versioned JSON API (OpenAPI), and the service layer enforces all rules (DEC-19). Added: server-side sessions in PostgreSQL with the two SES-01 clocks. A second developer starts/signs in locally; identity key and basic role/project deny cases pass. GATE-I2 is ready. Superseded by DEC-15: "Compose app/database". (revised 2026-12-02, DEC-15) |
| 2 · First usable project Kanban | Project/task creation; project board; task detail; status control and drag; stable ordering; selected board filters; selected search/My tasks basics; canonical permission checks and concurrency feedback. Include assignment notifications and activity for the task actions delivered in this increment. Added: live board (RT-01, RT-02, RT-07); open-editor change notice (RT-03); live notifications with the polling fallback (RT-04); live traffic excluded from the idle clock (RT-05); live-event access checks (03-access-control, AC-27). Added: administration screens for user roles, suspension, teams and memberships, because there is no generated admin site (DEC-15). Create project and task, move it, reload persistence, use keyboard/narrow view and deny unauthorized direct requests. Added: a second user sees the move within about 1 second without refresh. Run the atomic I2 catalogue. Added: manual card order per board with drag and non-drag reorder (KX-04 revised, KX-10, DEC-23); board Sort by on standard fields (KX-11, DEC-24); display IDs such as `T-1042` on cards and in search (KX-02, FND-01, DEC-26). Added: AT-92, AT-95, AT-96, AT-97 (standard fields) and AT-98 pass. (revised 2026-12-02, DEC-15, DEC-17, DEC-23, DEC-24, DEC-26) |
| 3 · Daily team working | Mixed team boards; comments; comment/status notification completion; task-change history; approved bulk actions and owner/assignee handover support. Added: custom field definitions and values for both tiers on tasks: organisation task fields and project custom fields on tasks, all nine field types (CF-01–CF-04, CF-06, CF-08–CF-14). Added: administration screens for field definitions. Added: the durable job worker (proposed Procrastinate, see ARCHITECTURE.md and ADR-0008) runs select-option removal mapping (CF-10). One shared task works across boards without duplicate counts; selected notifications respect current access; inactive ownership/assignment and bulk cases pass. Added: custom field validation, retire/restore, type change, limit, activity, board filter and promotion cases pass for tasks (AT-54–AT-61). Added: board Sort by on custom fields (KX-11, CF-15, DEC-24). AT-97 (custom fields) and AT-99 (no reminders or notifications) pass. (revised 2026-12-02, DEC-16, DEC-21, DEC-24) |
| 4 · Project oversight and content lifecycle | Project overview, dates/status/counts; risks/issues and written updates; correction/withdrawal policy; owner/grant management; approved archive/closed-project rules. Added: organisation fields on projects, organisation risk/issue fields and project custom fields on risks/issues, including "required when created" (CF-05) and the "Contributors only" mark (03-access-control). Owner/responsible-person boundaries and visible/withdrawn content cases pass; correction does not inadvertently refresh progress age. Added: AT-54–AT-58 pass for projects and risks/issues. Added: manual RAG rating with reason and history (PR-02, PR-05, DEC-22). AT-91 and AT-93 pass. (revised 2026-12-02, DEC-16, DEC-22) |
| 5 · On-screen dashboards and reports | Portfolio/project/team dashboards; four report views; five attention indicators; standard filters; current-state charts/tables and role-specific drill-through. Added: custom field filters and grouping (RCF-01, RCF-02); no attention flags from custom fields (RCF-05, RCF-06); dashboards do not update live (RT-06). Counts and flags reconcile; date boundaries and filter semantics pass; viewers receive only allowed aggregates/records. Added: AT-66 (dashboard part), AT-67 and AT-69 (on-screen part) pass. Added: RAG in standard filters, dashboards and M-09 counts, separate from the attention indicators (DEC-22). AT-47 (revised), AT-94 (on-screen part) and AT-99 (flags) pass. (revised 2026-12-02, DEC-16, DEC-17, DEC-21, DEC-22) |
| 6 · PDF and CSV outputs | Chosen export worker; Summary/Detailed PDFs; four CSV mappings; current-permission download checks; bounded temporary output cleanup and rendering protections. Added: `cf_` CSV columns (RCF-03) and custom fields in Summary and Detailed PDFs (RCF-04). Complete matching populations; no silent partial files; long narratives/large input/resource failures; revoked access and renderer-resource denial tested. Added: AT-68 and AT-69 (export part) pass. Added: RAG columns in CSV and RAG with its reason in both PDFs (DEC-22). AT-94 (export part) passes. (revised 2026-12-02, DEC-16, DEC-22) |
| 7 · Pilot and production readiness | Real-Okta staging verification; network/TLS; selected session/offboarding policy; monitoring; deployment/rollback; backup recovery; agreed browser/accessibility/performance tests. Production inputs closed; restoration meets confirmed RPO/RTO; record actual execution evidence and accountable release acceptance. |

DEC-18 scope boundary: no increment delivers calendar, timeline/Gantt or other view types, automations, formula or relation fields, task dependencies, file attachments, recurring items, time tracking, forms, email notifications, a PWA, saved personal views or Monday.com import (see 07-decision-register, DEC-18). No migration from Monday.com or any other tool is required (DEC-25).

### 2.4 First usable slice

Create a project → create a task with a responsible team → display the project board → change task status → reload and verify persistence. Include server-side authorisation from the start. Add mixed team views, discussion and project reporting in subsequent increments.

Added (P, DEC-17): A second signed-in contributor who views the same board must see the status change within about 1 second, without a manual refresh. The slice is still complete only after the reload check passes. (revised 2026-12-02, DEC-17)

## 3. Development and handover requirements

**DEV-01  C / P.** C: The development team owns the application, hosting, monitoring, backups and recovery. P: Human maintainers review AI-generated changes before merge/release and verify behaviour with executed checks, following official AI-tool guidance. (Source: 00-overview, References — v1.11 source [24].)

**DEV-02  P.** A clean checkout starts the application, PostgreSQL and the development-only OIDC provider through documented Compose configuration. LOCAL-01/02 (ARCHITECTURE.md) define genuine local sign-in and production rejection. Provide deterministic small and scale fixture profiles (FIX-01, FIX-02), migrations and documented app/check commands. Added: the application comprises the FastAPI API and worker processes and the built React front end. The local stack also starts Redis for real-time pub/sub, and Dex in its development profile. Superseded by DEC-15: "starts app/PostgreSQL". (revised 2026-12-02, DEC-15)

**DEV-03  P.** Keep repository guidance and one canonical versioned requirements source with generated readable views. The canonical source is the Markdown document set in the repository:

- `docs/requirements/` 00-overview, 01-work-management, 02-reporting, 03-access-control, 04-non-functional-and-operations, 06-delivery-and-acceptance and 07-decision-register
- `docs/ARCHITECTURE.md` (document number 05)
- `docs/adr/` architecture decision records.

The permission catalogue lives only in 03-access-control. Decisions and findings live only in 07-decision-register. Atomic acceptance cases derive from this document (TEST-01). Do not independently edit Word, JSON or other derived copies; regenerate them together from the Markdown source. Version code, locks (Python and TypeScript), migrations, OpenAPI contract, checks and runbooks; exclude production secrets. Superseded: "The v1.11 build pack includes section Markdown, a permission catalogue, decisions/findings and atomic acceptance cases." (revised 2026-12-02, document-set split; DEC-15)

**DEV-04  P.** Use small reviewable changes and tests derived from these acceptance criteria, prioritising access control, shared tasks, stale updates, identity and persistence. Added: give the same priority to live-event access (03-access-control, AC-27) and custom field permissions (03-access-control, AC-23–AC-26). Record actual check results and maintain the deployment/restore runbook. (revised 2026-12-02, DEC-16, DEC-17)

## 4. Fixtures and acceptance handover

**FIX-01  P.** Provide a small deterministic profile for ordinary local/CI work: 12 accounts, four teams, 12 projects, 80 tasks, 160 comments, 16 risks/issues and 16 updates. Cover all roles, grants, lifecycle/workflow/archive states, zero/multiple/inactive-only assignees and boundary dates. Use synthetic identities, a fixed seed and an injected reference clock.

Added (revised 2026-12-02, DEC-16): The small profile also contains custom field definitions and values:

- organisation fields of all nine types (text, long text, number, date, single-select, multi-select, person, checkbox, URL) for each record type: project, task and risk/issue
- project custom fields of all nine types on tasks and on risks/issues of at least two projects, one of them restricted
- at least one retired field with stored values, and one field restored after retirement
- at least one organisation project field and one organisation risk/issue field marked "Contributors only"
- at least one organisation project field marked "required when created", with older projects that have no value
- at least one single-select organisation project field suitable for grouping (RCF-02), with some projects that have no value
- organisation task fields with "show on cards" on and off, and project custom fields chosen and not chosen for cards
- select fields with coloured options, including an option with values ready for removal mapping (CF-10)
- person values that refer to enabled users, to suspended users and to users without access to the record
- values at each CF-11 boundary (text 500, long text 10,000 and URL 2,000 characters; number ±10^15 with 6 decimal places), Unicode text and empty values.

Added (revised 2026-12-02, DEC-21, DEC-22, DEC-23): The small profile also contains:

- RAG ratings in all four states (Red, Amber, Green, Not rated), including projects with a RAG history of several entries and Completed or Cancelled projects with a RAG rating
- manual card orders on project boards and on team boards, where the two orders differ for the same tasks
- task custom fields used as a due date (date), priority (single-select) and labels (multi-select), with past, today and future dates (AT-99).

**FIX-02  P.** Provide a separate scale profile: 350 accounts, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a largest board of 5,000 tasks, tested with 30 mixed active users. Proposed distribution: 40,000 project tasks, 10,000 operational tasks, 1,000 risks/issues and 1,000 updates. Include long text, denied/restricted paths and export/revocation cases. These are workload assumptions, not business limits.

Added (revised 2026-12-02, DEC-16): The scale profile also contains custom field definitions and values of both tiers and all nine types on projects, tasks and risks/issues. At least one record type has the CF-11 maximum of 50 active organisation fields. The project with the largest board has the maximum of 30 active project custom fields. Populate values on every record type at realistic density, including long text and multi-select values. Include one select field with 100 options. Use these values for board filter, report filter, grouping, CSV and PDF performance and export checks. The exact value density is a workload assumption to record, not a business limit.

Added (revised 2026-12-02, DEC-22, DEC-23): The scale profile also contains RAG ratings in all four states with history, and manual card orders on project boards and team boards, including the largest board. Use them for RAG filter, M-09, reorder and board sort performance checks.

**FIX-03  P.** Version the generator/schema and refuse production fixture loading. Compute expected actor-specific counts independently of production selectors. Added: also compute expected custom field filter, grouping and export results independently of production selectors. Use the scale fixture for performance/export/recovery gates, not every low-impact edit. No real people, credentials or external messages are required. (revised 2026-12-02, DEC-16)

**TEST-01  P.** Retain AT-01–AT-69, and the access tests from AT-70 onward in 03-access-control, as parent aliases; the build pack splits them into independently verifiable child cases with basis, setup, action, one expected outcome, source requirements and execution state. New cases reference KX/FND/MY/NT/PUB/POL/JOB/LOCAL contracts, and the CF, RT, RCF and AC-23–AC-27 rules. Every application case is Not run. A test plan is not implementation evidence. Superseded: "Retain AT-01–AT-53 as parent aliases". Added: AT-93–AT-99 in this document and AT-91–AT-92 in 03-access-control are also parent aliases. New cases also reference PR-05, KX-10, KX-11, CF-15 and M-09. (revised 2026-12-02, DEC-16, DEC-17, DEC-21–DEC-24, DEC-26)

**DOC-01  P.** The repository document set is the Markdown files listed in DEV-03: requirement documents 00–04, 06 and 07, ARCHITECTURE.md (number 05) and the ADRs. Each requirement lives in exactly one document; other documents refer to its ID. Canonical policy, decision and findings data, atomic acceptance cases and delivery/deployment/fixture contracts derive from these documents. Generate review and build views together from them. Adopt one versioned source at handover and regenerate derivatives; never maintain more than one independent permission definition. Preserve C/P/O markers in AI coding prompts and cite requirement/decision IDs for each change. Superseded: "The accompanying repository pack contains section Markdown, canonical policy/decision/findings JSON, atomic acceptance and delivery/deployment/fixture contracts … never maintain three independent permission definitions." (revised 2026-12-02, document-set split)

## 5. Acceptance tests

### 5.1 Conventions

Use these scenarios as implementation checks. C criteria verify agreed behaviours; P criteria verify the proposed design if adopted. Test with at least two teams, a cross-team project, an operational task and several users.

Access tests and the access-control test boundary are in 03-access-control. Where a functional test below touches a permission, the deny cases are tested there.

### 5.2 Acceptance test index

The planned increment column is P. It shows the first increment in which each test is expected to pass.

| ID | Basis | Subject | Location | Planned increment (P) |
| :---- | :---: | :---- | :---- | :---: |
| AT-01 | C | Project creation and initial owner | This document, 5.3 | 2 |
| AT-02 | C | Owner manages project records | This document, 5.3 | 4 |
| AT-03 | C | Project list status and column counts | This document, 5.3 | 4 |
| AT-04 | C | Project and team board membership | This document, 5.3 | 3 |
| AT-05 | C | One responsible team, equal assignees | This document, 5.3 | 2 |
| AT-06 | C | Four workflow columns | This document, 5.3 | 2 |
| AT-07 | C | Cross-team editing, viewers cannot write | This document, 5.3 | 2 |
| AT-08 | C | Comments, edit and hide | This document, 5.3 | 3 |
| AT-09 | P | Shared task across two boards | This document, 5.3 | 3 |
| AT-10 | P | Task reassigned between teams | This document, 5.3 | 3 |
| AT-11 | P | Single counting of a shared task | This document, 5.3 | 3 |
| AT-12 | P | Risks/issues separate from tasks | This document, 5.3 | 4 |
| AT-13 | P | New task defaults and transitions | This document, 5.3 | 2 |
| AT-14 | C | Restricted project grants | 03-access-control | — |
| AT-15 | P | Removal of access routes | 03-access-control | — |
| AT-16 | P | Ungranted user and restricted tasks | 03-access-control | — |
| AT-17 | C | Task project-link authority | 03-access-control | — |
| AT-18 | P | Permitted project-link change | 03-access-control | — |
| AT-19 | P | Owner transfer | 03-access-control | — |
| AT-20 | C | First sign-in admission | 03-access-control | — |
| AT-21 | P | Issuer/subject identity | 03-access-control | — |
| AT-22 | C / P | Viewer at first admission | 03-access-control | — |
| AT-23 | C / P | User not assigned in Okta | 03-access-control | — |
| AT-24 | P | Local permission changes and suspension | 03-access-control | — |
| AT-25 | P | Project archive and task flags | This document, 5.5 | 4 |
| AT-26 | P | Restore rules for archived work | This document, 5.5 | 4 |
| AT-27 | C / P | Archive and restore authority | This document, 5.5 | 4 |
| AT-28 | P | Stale write rejection | This document, 5.5 | 2 |
| AT-29 | P | Hidden comment placeholder | This document, 5.5 | 3 |
| AT-30 | P / O | Session revocation, restart, restore | This document, 5.5 | 7 |
| AT-31 | P | Responsive and accessible journeys | This document, 5.6 | 2 (final in 7) |
| AT-32 | P | Representative workload | This document, 5.6 | 7 |
| AT-33 | C / P | Runbook deployment and network access | This document, 5.6 | 7 |
| AT-34 | C / P | Recovery point and recovery time | This document, 5.6 | 7 |
| AT-35 | P | Session limits and suspension | This document, 5.6 | 1 (final in 7) |
| AT-36 | P | Update and rollback rehearsal | This document, 5.6 | 7 |
| AT-37 | P | Field boundaries and pagination | This document, 5.6 | 2 |
| AT-38 | C | Viewer is read-only | 03-access-control | — |
| AT-39 | C / P | Grants do not confer Contributor | 03-access-control | — |
| AT-40 | P | Newcomer starts local environment | This document, 5.7 | 1 |
| AT-41 | C | Viewer task counts without details | 03-access-control | — |
| AT-42 | P | Report counting of shared tasks and projects | This document, 5.8 | 5 |
| AT-43 | P | Viewer reporting boundary | 03-access-control | — |
| AT-44 | C / P | Filters, populations and reconciliation | This document, 5.8 | 5 (exports in 6) |
| AT-45 | C / P | Target and update date rules | This document, 5.8 | 5 |
| AT-46 | P | Archive and moves in reports | This document, 5.8 | 5 |
| AT-47 | C | No calculated health rating; RAG and five indicators separate (revised, DEC-22) | This document, 5.8 | 5 |
| AT-48 | C | Current position only | This document, 5.8 | 5 |
| AT-49 | C / P | Summary and Detailed PDFs, CSV | This document, 5.8 | 6 |
| AT-50 | C | Dashboards and reports provided | This document, 5.8 | 5 (exports in 6) |
| AT-51 | C / P | Five manual lifecycle labels | This document, 5.9 | 4 |
| AT-52 | C / P | Indicator boundary dates | This document, 5.9 | 5 |
| AT-53 | C | Dashboard presentation | This document, 5.9 | 5 |
| AT-54 | P | Custom field tiers and record types | This document, 5.10 | 3 (projects, risks in 4) |
| AT-55 | P | Field type validation and value limits | This document, 5.10 | 3 (projects, risks in 4) |
| AT-56 | P | Optional and required fields, display | This document, 5.10 | 3 (required in 4) |
| AT-57 | P | Retire and restore | This document, 5.10 | 3 |
| AT-58 | P | Type changes and option removal mapping | This document, 5.10 | 3 |
| AT-59 | P | Definition limits | This document, 5.10 | 3 |
| AT-60 | P | Custom field activity and audit | This document, 5.10 | 3 |
| AT-61 | P | Board filters, search and promotion | This document, 5.10 | 3 |
| AT-62 | P | Live board propagation and drag | This document, 5.11 | 2 |
| AT-63 | P | Open editor change notice | This document, 5.11 | 2 |
| AT-64 | P | Live notifications and polling fallback | This document, 5.11 | 2 |
| AT-65 | P | Reconnect catch-up | This document, 5.11 | 2 |
| AT-66 | P | Live traffic, idle session and dashboards | This document, 5.11 | 2 (dashboards in 5) |
| AT-67 | P | Custom field report filters and grouping | This document, 5.12 | 5 |
| AT-68 | P | Custom fields in CSV and PDF | This document, 5.12 | 6 |
| AT-69 | P | No attention flags from custom fields | This document, 5.12 | 5 (exports in 6) |
| AT-70–AT-90 | P | Access tests for custom fields and live events | 03-access-control | — |
| AT-91 | P | RAG rating authority and viewer read | 03-access-control | — |
| AT-92 | P | Reorder denial and restricted-board reorder | 03-access-control | — |
| AT-93 | P | RAG set, history and reason rules | This document, 5.13 | 4 |
| AT-94 | P | RAG in filters, dashboards, CSV and PDFs | This document, 5.13 | 5 (exports in 6) |
| AT-95 | P | Manual reorder and per-board order | This document, 5.13 | 2 |
| AT-96 | P | Non-drag reorder, concurrency, live propagation | This document, 5.13 | 2 |
| AT-97 | P | Board Sort by | This document, 5.13 | 2 (custom fields in 3) |
| AT-98 | P | Display IDs | This document, 5.13 | 2 |
| AT-99 | P | Custom fields as due date, priority and labels | This document, 5.13 | 3 (flags in 5) |

### 5.3 Core workflows

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-01 | C | Given an admitted contributor/admin, creating a project adds it to the combined list with a board. The creator is its initial owner. Portfolio viewers cannot create projects. |
| AT-02 | C | Given a project, its owner can record dates, priority, status and updates, and create risks/issues. An ordinary non-owner cannot change those project records. |
| AT-03 | C | Given a project with tasks in every column, the project list shows manual project status and counts for all four columns. Finishing all tasks does not change manual project status. |
| AT-04 | C | Given one project with tasks owned by Teams A and B, its board shows both sets. Each team board includes only its own tasks plus that team's operational tasks. |
| AT-05 | C | Given a task, it has one responsible team and can have multiple equal assignees. There is no special lead-assignee privilege. |
| AT-06 | C | Given any project or team board, it uses To Do, In Progress, Blocked and Done. Moving a card into Blocked represents blocked progress. |
| AT-07 | C | Given a visible task, an unassigned contributor from another team can edit it and move its card. Team/assignment do not restrict editing. Portfolio viewers cannot write. |
| AT-08 | C | A contributor with task access can comment and edit their own comment. Another ordinary user cannot edit it; an admin may hide it while retaining it. Viewers cannot comment. |
| AT-09 | P | Given a project task on two boards, changing its status or adding a comment through one board produces the same saved task and discussion when either view is reloaded. |
| AT-10 | P | Given a task reassigned from Team A to Team B, it leaves A's active board and appears on B's next load. Its ID, project and comments remain unchanged. |
| AT-11 | P | Given one task with three assignees and two board appearances, project and relevant team totals count that task once each, not three or two times. |
| AT-12 | P | Given a separate risk/issue record, updating its status does not move a task or affect task counts. Appending a progress update preserves earlier entries. |
| AT-13 | P | Given a new task, it starts To Do and may be unassigned. An authorised user can reopen Done or choose any destination when leaving Blocked. |

Note (2026-12-02, DEC-17): AT-09 and AT-10 still verify the reloaded state. AT-62 verifies that the same changes also reach open boards within about 1 second.

### 5.4 Access and identity tests

AT-14–AT-24, AT-38, AT-39, AT-41 and AT-43 are in 03-access-control, with the access-control test boundary. New access tests for custom fields (AC-23–AC-26) and live events (AC-27) are AT-70 onward in 03-access-control. Access tests for the RAG rating and manual card order are AT-91–AT-92 in 03-access-control (added 2026-12-02, DEC-22, DEC-23). See the index in 5.2.

### 5.5 Lifecycle, reliability and delivery checks

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-25 | P | Given a project with active and individually archived tasks, archiving the project removes all its tasks from active boards/counts. Task workflow and individual archive flags do not change. |
| AT-26 | P | Given an archived project, restoring a task alone does not return it to active boards. Restoring the project returns only tasks whose own archive flags are clear. |
| AT-27 | C / P | Given archived work, owner/admin can restore a project and contributors/admins with task access can restore tasks. Viewers cannot write; archive state does not broaden visibility. |
| AT-28 | P | Given two editors of the same revision, after one saves, the other's stale write is rejected with a reload message. The first edit is not silently lost and no partial changes are committed. |
| AT-29 | P | Given a hidden comment, ordinary responses retain a placeholder without its body. The retained original is available to administrators, with moderation actor/time. |
| AT-30 | P / O | Given the agreed deployment policy, logout and user offboarding revoke application sessions within that policy. A service restart preserves business records, and a backup restore is demonstrated. |

The proposed quality requirements that these checks support are in 04-non-functional-and-operations.

### 5.6 Additional acceptance scenarios

P: Apply these checks when the corresponding proposals are adopted. They supplement AT-01 to AT-30 and do not represent tests already run on an application.

**AT-31  P.** Complete project/task/comment/status journeys on the supported screen sizes, with keyboard and simple-pointer alternatives. Evaluate applicable WCAG 2.2 A and AA criteria.

**AT-32  P.** Test the representative workload dataset (04-non-functional-and-operations, Operating targets and recovery) with 30 active users total across contributors and viewers, using realistic reads/writes and large/restricted boards. Verify response targets; idle sessions do not count as active load.

**AT-33  C / P.** P: A second operator deploys from the runbook; restarts/replacement preserve records and configuration. C: Use is permitted from the organisational network/VPN and denied from outside, even for an assigned Okta user.

**AT-34  C / P.** C: Verify at most 24 elapsed hours of data loss, and recovery within four supported business hours. P: Restore cleanly; check data/timestamps, invalidate restored sessions and reconcile later access changes before reopening.

**AT-35  P.** Verify idle/absolute session limits, logout scope and denial after local suspension. Background refresh does not keep an inactive session alive.

**AT-36  P.** Rehearse a versioned application update and its rollback or recovery path, including database-migration compatibility.

**AT-37  P.** Check field boundaries, Unicode input and pagination. No text is silently truncated; complete counts remain correct and hidden records remain hidden.

The field boundaries are in 01-work-management (validation and field limits). Custom field value limits are verified by AT-55.

### 5.7 Development handover

**AT-40  P.** A developer unfamiliar with the original AI sessions can start the local environment and run the relevant checks from the repository instructions.

### 5.8 Development and reporting acceptance

C criteria verify the selected reporting scope. P criteria verify proposed implementation details if adopted. These supplement AT-01 to AT-41 and describe future verification, not tests already run on an application.

**AT-42  P.** A task with three assignees appears on its project and team boards. Each relevant report counts one task. A project involving two teams appears once in the portfolio total; summed team project counts are not presented as a distinct total.

**AT-44  C / P.** C: Standard filters affect the selected report population; both PDF options and CSV include all matching permitted records across pages. P: With unchanged data and permissions, cards, charts, tables and exports reconcile. A role/grant change refreshes results; generation and download enforce the requester's current scope.

**AT-45  C / P.** C: A target of today is not past target. Missing dates and missing written updates stay distinct; task or grant edits do not refresh a written update. P: Preserve zero-task handling and apply the agreed reporting timezone and elapsed-time interpretation.

**AT-46  P.** Archive/restore obeys the independent project/task rules and does not count as task completion. Team/project moves affect the next current report without duplicating tasks. Archived reports show current retained records, not the records as they stood on the archive date.

**AT-47  C.** The system shows no calculated health rating or score. The manual RAG rating (DEC-22) and the five attention indicators are shown separately and are never combined. Preserve manually maintained project status. Completed, Cancelled and archived projects receive no attention flags, even if their targets or updates would otherwise qualify. (revised 2026-12-02, DEC-22)

Superseded in part by DEC-22: "Use existing project information without an overall health rating or score. Preserve manually maintained project status and five separate attention indicators. Completed, Cancelled and archived projects receive no attention flags, even if their targets or updates would otherwise qualify."

**AT-48  C.** Reporting exposes current position only: no prior-state selector, period comparisons, completion trends or duration analytics. Existing comments and permitted project-update records remain governed by their existing access and retention requirements.

**AT-49  C / P.** C: Users can generate Summary or Detailed PDFs and download CSVs on demand. Summary labels the latest-update extract and date; Detailed contains the full applicable latest update and unresolved risk/issue text, including content longer than one page. P: Verify permitted content, readable files, keyboard/narrow-screen use and visible refresh errors.

**AT-50  C.** Provide portfolio, project and team dashboards and the portfolio status, project summary, risks/issues and team-work reports under the agreed roles. Standard filters are available; saved personal view management and scheduled reporting are outside the first release.

### 5.9 Acceptance scenarios for the selected reporting rules

**AT-51  C / P.** C: Support exactly the five agreed manual lifecycle labels. Task completion and attention indicators do not set project status. Initial status Planned remains a proposed creation default.

**AT-52  C / P.** C: Exercise targets today, day +29 and day +30; missing updates; overlapping flags; several blocked tasks; and every lifecycle/archive state. A missing update is never also stale, consistent with confirmed M-05 (02-reporting). P: Under elapsed-time ageing, verify exactly 14 days versus just older.

**AT-53  C.** Provide count cards, current-state bar charts, attention lists and sortable tables. Accessible chart equivalents show the same permitted counts. Viewer drill-through never exposes tasks or boards; no trend or health-score output appears.

### 5.10 Configurable fields (new, DEC-16)

These tests verify CF-01–CF-14 in 01-work-management. They are all P, because they test proposed detail rules. The confirmed parts (CF-01–CF-03) are tested through them. Permission deny cases are in 03-access-control (AT-70 onward). Use the FIX-01 custom field data.

**AT-54  P. Tiers and record types (CF-01, CF-02, CF-04).**
- Given an administrator, they create an organisation field for each record type: project, task and risk/issue.
- Each organisation field must appear on every record of its target type, in every project.
- Given a project owner, they create a project custom field on tasks and a project custom field on risks/issues of their project.
- Each project custom field must appear only on records of that project.
- An attempt to create a project custom field that targets the project record must be rejected.
- Each new field must get a generated key. The key must not change when the label, help text or display order changes.
- An attempt to change a field key must be rejected.

**AT-55  P. Field type validation and value limits (CF-03, CF-08, CF-11).**
- For each of the nine field types, saving a valid value must succeed, and the saved value must read back unchanged.
- Text must accept 500 characters and reject 501. Long text must accept 10,000 characters and reject 10,001.
- URL must accept an http or https URL of 2,000 characters. It must reject 2,001 characters and any other scheme, for example `javascript:` or `ftp:`.
- Number must accept ±10^15 and values with 6 decimal places. It must reject values outside ±10^15 and values with 7 decimal places.
- Date must accept a valid date and reject an invalid date.
- Single-select must accept one active option only. Multi-select must accept only active options of that field.
- Person must accept only enabled users. The person picker must list only enabled users.
- Checkbox must accept only true and false.
- Text that contains HTML must be stored as plain text and shown escaped.
- No rejected value may be silently truncated. The error must name the field.
- Given a stored person value for a user who is later suspended, the value must stay stored and must show the person as inactive.

**AT-56  P. Optional and required fields, and display (CF-05, CF-06).**
- Given organisation task fields and project custom fields on tasks, quick task creation (KX-06) must succeed with only the fields that KX-06 requires.
- Given an organisation project field marked "required when created", creating a project without a value must be rejected. The same applies to a risk/issue field.
- Projects created before the field became required must stay valid and readable.
- At the next edit of such a project, the save must require a value for the field.
- An organisation task field with "show on cards" on must show on cards of project and team boards. With the setting off, it must not show on cards.
- On a project board, project custom fields that the owner selects must show on cards. Other project custom fields must not show on cards.
- Team boards must show organisation fields only.
- Task detail must always show all active project custom fields of the task's project.

**AT-57  P. Retire and restore (CF-09).**
- Given a field with stored values, retiring it must hide it from forms, cards, board filters and new reports.
- The stored values must stay in the database unchanged.
- No API operation may hard-delete a field definition.
- Restoring the field must show it again with the same values.
- The administrator must be able to restore an organisation field. The project owner must be able to restore a project custom field.

**AT-58  P. Type changes and select-option changes (CF-10).**
- The conversions text → long text, single-select → multi-select, number → text and date → text must succeed and keep every stored value.
- Every other type change must be rejected with a message that a new field is needed.
- Renaming a select option must show the new label everywhere the option is used. Stored values must not change.
- Removing an option that has values must require a mapping to another option or to empty.
- A background job must apply the mapping. Each changed record must get exactly one activity event.
- After the job ends, no record may hold the removed option.

**AT-59  P. Definition limits (CF-11).**
- The 51st active organisation field for one record type must be rejected.
- The 31st active project custom field for one project must be rejected.
- The 101st option of one select field must be rejected.
- Retired fields must not count toward the active-field limits.
- Restoring a retired field when the active limit is already reached must be rejected.

**AT-60  P. Activity and audit (CF-12).**
- A change to a custom field value on a task must add a task activity event (ACT-01) with the before and after values.
- A change to a long text field value must add an edit event without the old text.
- A select-option removal mapping must add one event per changed record (see AT-58).
- Creating, changing, retiring, restoring and promoting a definition must add an administrator audit entry.

**AT-61  P. Board filters, search and promotion (CF-13, CF-14).**
- Board filters must offer organisation fields of type single-select, multi-select, person, checkbox, date (as a range) and number (as a range).
- Board filters must not offer text, long text or URL fields.
- A project board must also offer that project's fields of the filterable types. A team board must not offer project custom fields.
- Filtered column counts must be computed before pagination.
- A search (FND-01) for text that exists only in a custom field value must not return the record.
- Given a project custom field with values, an administrator promotes it to an organisation field. All stored values must stay unchanged.
- After promotion, the field must be available in organisation board filters and in report filters (see AT-67).

### 5.11 Real-time updates (new, DEC-17)

These tests verify RT-01–RT-07 in 01-work-management. They are all P. RT-01 is confirmed, but the measurement method below is proposed. Live-event access tests (AC-27) are in 03-access-control (AT-70 onward). Use two signed-in contributors, A and B, unless the test says otherwise.

**AT-62  P. Live board propagation and drag (RT-01, RT-02).**
- Given A and B view the same project board, A moves a card. B must see the card in its new column within about 1 second, without a manual refresh.
- The same must apply to task creation, edits of card fields, assignment changes and archive. The same must apply to a team board and to an open task detail or project page.
- Proposed measure: at least 95% of changes appear on B's screen within 1 second of A's saved acknowledgement. Measure on the agreed LAN/VPN connection at the AT-32 workload.
- Column counts on B's board must update in place.
- Given B is dragging a card, A moves that card or other cards. B's dragged card must not move until B drops it. After the drop, the CON-01 rules decide whether B's move saves.
- Given a filter on B's board, A changes a task so that it no longer matches. The task must leave B's board with a short notice.
- B's board must show the connection indicator: Live, or Reconnecting with the time of the last update received.

**AT-63  P. Open editor change notice (RT-03).**
- Given B has a task open in an editor with unsaved text, A changes the same task.
- B must see "Changed by A" and the new values.
- B's unsaved text must not be discarded or replaced.
- When B saves with the old revision, the CON-01 conflict rules must apply (see AT-28). B's unsaved text must still be available after the conflict message.

**AT-64  P. Live notifications and polling fallback (RT-04).**
- Given B is signed in, A assigns B to a task and then comments on that task (NT-01). B's notifications and unread count must update without a manual refresh.
- Given B's live connection is blocked, the client must poll for notifications at most every 60 seconds.
- While the connection is blocked, a new notification must appear for B within one polling interval.
- When the live connection returns, live delivery must resume. No notification may appear twice.

**AT-65  P. Reconnect catch-up (RT-07).**
- Given B's board loses its connection for a short time while A makes changes, the client must apply the missed events after it reconnects. B's board must then match the saved state.
- Given B misses more events than the replay limit in ARCHITECTURE.md (Real-time collaboration), the client must reload the board. B's board must then match the saved state.
- No presence ("who is viewing") must show, because presence is not in the first release.

**AT-66  P. Live traffic, idle session and dashboards (RT-05, RT-06).**
- Given B leaves a live board open with no user action, A keeps making changes that B receives.
- B's session must still reach its idle deadline (SES-01, 04-non-functional-and-operations). The next protected request after the deadline must be rejected.
- Received events, heartbeats and notification polling must not refresh the idle clock.
- Given B views a dashboard or report, A changes a task in its population. The dashboard values must not change live.
- The dashboard can show "New changes available — Refresh". After B selects Refresh, the values must show the current position (DASH-02, RP-05, CR-01 in 02-reporting).

### 5.12 Custom fields in reporting (new, DEC-16)

These tests verify RCF-01–RCF-06 in 02-reporting. They are all P. Viewer exclusion of "Contributors only" fields, and the disclosure revision for field changes, are tested in 03-access-control (AT-70 onward).

**AT-67  P. Report filters and grouping (RCF-01, RCF-02).**
- Standard report filters (DB-05, FL-01) must offer active organisation fields on projects and organisation risk/issue fields of the filterable types.
- Team report filters must offer organisation task fields of the filterable types.
- Retired fields must not appear as filters.
- A filter on a custom field must change cards, charts, tables and exports together, and they must reconcile (AT-44).
- Given an organisation single-select project field, the portfolio dashboard and the portfolio status report must group by it.
- Group counts must be distinct project counts. Every matching project must appear in exactly one group, including projects with no value.

**AT-68  P. Custom fields in CSV and PDF (RCF-03, RCF-04).**
- A CSV must contain the standard keys first. Then it must contain one `cf_<key>` column per active organisation field of the report's record type, in display order.
- CSV values must use these formats: select = option label; multi-select and person = a JSON array (person as `{user_id, name}`); checkbox `true` or `false`; date `YYYY-MM-DD`; number as plain digits; empty = blank.
- Project custom fields must appear in the CSV only when the report is filtered to exactly one project.
- Retired fields must not appear in the CSV.
- A Summary PDF must show only the organisation fields marked "show in summary".
- A Detailed PDF must show all active organisation fields of the record type. It must also show project custom fields when the report covers exactly one project.
- Long text values of 10,000 characters must appear complete in the Detailed PDF and the CSV.

**AT-69  P. No attention flags from custom fields (RCF-05, RCF-06).**
- Given a custom date field with a past date, the project must get no attention flag from it. The field must not count as a target date.
- The five confirmed indicators (DASH-08) must stay the only attention flags.
- Given an administrator field named "RAG status", the system must not calculate, combine or highlight it. It must be reported like any other field.
- The built-in manual RAG rating is the official rating (RCF-06 revised, DEC-22). It must not create an attention flag. AT-94 tests it. (revised 2026-12-02, DEC-22)
- Superseded by DEC-22, which closes OI-02: "RCF-06 is subject to OI-02 (see 07-decision-register). If OI-02 rejects such fields, replace this part of the test."

### 5.13 RAG rating, card order, board sort, display IDs and custom field data (new, DEC-21–DEC-24, DEC-26)

These tests verify PR-02 and PR-05, KX-04 (revised), KX-10, KX-11, CF-15, KX-02 and FND-01 in 01-work-management, and the RAG reporting rules in 02-reporting. They are all P. Access deny cases are AT-91 and AT-92 in 03-access-control. Use the FIX-01 RAG, card order and custom field data. (added 2026-12-02)

**AT-93  P. RAG set, change history and reason rules (PR-02, PR-05, DEC-22).**
- Given a new project created without a RAG rating, its RAG must be Not rated.
- Given the project owner, they set RAG to Amber with a reason. The project must show Amber with the reason, who set it and when.
- Setting or changing RAG without a reason, or with a blank reason, must be rejected.
- A reason of 500 characters must be accepted. A reason of 501 characters must be rejected without truncation.
- Each change must add a new project history entry with value, reason, actor and time. Earlier entries must stay unchanged. The latest entry must be the current RAG.
- Changing RAG must not change lifecycle status, priority or dates. Changing tasks must not change RAG.
- Given a Completed or a Cancelled project, it must keep its last RAG. The owner must still be able to change it.
- RAG must show as text and colour together, never colour alone.

**AT-94  P. RAG in filters, dashboards, CSV and PDFs (DEC-22, M-09).**
- Standard report filters (DB-05, FL-01) must offer Red, Amber, Green and Not rated. A RAG filter must change cards, charts, tables and exports together, and they must reconcile (AT-44).
- The portfolio and project dashboards must show the current RAG with its reason and date.
- M-09 must count distinct permitted projects by current RAG, including Not rated. The counts must stay separate from the attention indicators and must not be combined with them.
- RAG must never create an attention flag. A Red project with no indicator condition must have no attention flag.
- The portfolio status CSV and the project summary CSV must contain `rag`, `rag_reason`, `rag_set_at` (UTC ISO) and `rag_set_by` after `priority`. `rag` must be `red`, `amber` or `green`, or blank when not rated.
- The Summary PDF and the Detailed PDF must show RAG and its reason.

**AT-95  P. Manual reorder and per-board order (KX-04 revised, KX-10, DEC-23).**
- Given a project task that is also on a team board, reordering it on the project board must not change the team board order. Reordering it on the team board must not change the project board order.
- A new task must appear at the bottom of To Do on every board where it appears.
- A drag to another column must place the card at the drop position.
- The non-drag Move to control must place the card at the bottom of the destination column.
- Comments, edits and assignee changes must not change a card's position.
- Given a task that leaves a board and later returns (team change, project-link change or restore), it must appear at the bottom of its column on that board.
- Every order must stay the same after a reload.

**AT-96  P. Non-drag reorder, concurrent reorders and live propagation (KX-10, RT-01).**
- Move up, Move down, Move to top and Move to bottom in the card menu must work with the keyboard only and with a simple tap.
- Move to top and Move to bottom must work on the whole column, including cards that are not loaded yet.
- Given A and B reorder cards in the same column at the same moment, both requests must succeed. The final position must follow the last write.
- A reorder must not conflict with a detail edit or a workflow move of the same task. It must not be recorded in task activity.
- Given another user viewing the same board, the new order must appear within about 1 second without a manual refresh.
- Given an active board filter, a reorder must place the card relative to its visible neighbours.

**AT-97  P. Board Sort by (KX-11, CF-15, DEC-24).**
- Sort by must offer manual order (default), task ID, title, time entered the current column, last updated, and every active sortable custom field shown on that board. Team boards must offer organisation fields only.
- For each sortable type, ascending and descending sorts must follow CF-15: text and URL case-insensitive, number, date, checkbox (unchecked first in ascending order), single-select by the field's option order (not alphabetically), person by display name.
- Long text and multi-select fields must not be offered.
- Empty values must always be last, in both directions.
- The sort must apply within each column and across paging, with no card missing or repeated.
- While a sort is active, drag-to-reorder within a column must be off and the board must say so. Moving a card to another column must still work.
- Clearing the sort must return the manual order unchanged.
- The sort must stay in the page address and in the return-to-board state (KX-07). It must not be saved for the user. A new visit to the board must show the manual order.
- Report tables, dashboards, My tasks and search must not offer sorting by custom fields.

**AT-98  P. Display IDs (KX-02, FND-01, DEC-26).**
- Each new task must get a display ID such as `T-1042` from a sequence. IDs must be unique and must never change, including after a project-link move or a team change.
- Cards and task detail must show the display ID.
- Search for an exact display ID must return that task. Search for an ID prefix must return the matching tasks.
- Search by ID must return only tasks the user can read (AC-21).
- If the architecture proposal for project and risk/issue prefixes is adopted, the same checks apply to them.

**AT-99  P. Custom fields used as due date, priority and labels (DEC-21).**
- Given task custom fields "Due date" (date), "Priority" (single-select) and "Labels" (multi-select), users can set, filter and sort by them like any other custom field.
- A past, today or near "Due date" must create no attention flag, no deadline reminder and no notification.
- A change to "Priority" or "Labels" must create no notification.
- The system must not treat these fields as the built-in task due date, task priority or labels. Reports must not count them as target dates (RCF-05).

## 6. Changes from specification v1.11

### 6.1 Content moved here

| Content | v1.11 location |
| :---- | :---- |
| GATE-I2 and the seven-increment sequence | §12 "Proposed implementation sequence and decision gate" |
| GATE-I2 wording, GATE-I2.P and the export approval paragraph | §37 (gate paragraphs only; High findings, decision register and deployment responsibilities are in 07-decision-register) |
| First usable slice | §10 |
| AT-01–AT-13 | §10 |
| AT-25–AT-30 | §12 |
| AT-31–AT-37 | §18 "Additional acceptance scenarios" |
| DEV-01–DEV-04, AT-40 | §19 |
| AT-42, AT-44–AT-50 | §25 |
| AT-51–AT-53 | §26 |
| FIX-01–FIX-03, TEST-01, DOC-01 | §37 "Fixtures and acceptance handover" |
| LOCAL-02 demonstration (by reference) | §36 (requirement now in ARCHITECTURE.md) |
| Access tests (index only) | §11, §19, §25 (requirements now in 03-access-control) |

The §12 "Proposed quality requirements" are in 04-non-functional-and-operations. The §18 decision table and the §18 note on DEC-01–DEC-14 are in 07-decision-register.

### 6.2 Revised requirements

| ID / item | Change | Decision |
| :---- | :---- | :---- |
| Increment 1 | Compose stack is FastAPI, React, PostgreSQL, Redis and Dex. API-first UI and SES-01 sessions added | DEC-15, DEC-19 |
| Increment 2 | Live board, editor notice, live notifications, idle-clock rule, live-event access and administration screens added | DEC-15, DEC-17 |
| Increment 3 | Custom field definitions and values (both tiers, tasks), field administration screens and job worker for option mapping added | DEC-16 |
| Increment 4 | Project and risk/issue custom fields added | DEC-16 |
| Increment 5 | Custom field filters, grouping and no-flag rule added. Dashboards not live | DEC-16, DEC-17 |
| Increment 6 | `cf_` CSV columns and custom fields in PDFs added | DEC-16 |
| First usable slice | Live check by a second user added | DEC-17 |
| DEV-02 | Local stack components updated | DEC-15 |
| DEV-03 | Canonical source is the split Markdown document set. TypeScript locks and OpenAPI contract added | Document-set split, DEC-15 |
| DEV-04 | Live-event and custom field access added to test priorities | DEC-16, DEC-17 |
| FIX-01 | Custom field definitions and values added (both tiers, all nine types) | DEC-16 |
| FIX-02 | Custom field definitions and values at scale added | DEC-16 |
| FIX-03 | Independent expected results for custom field filters, grouping and exports added | DEC-16 |
| TEST-01 | Range extended to AT-69 and AT-70 onward. CF, RT, RCF, AC-23–AC-27 references added | DEC-16, DEC-17 |
| DOC-01 | Repository pack replaced by the split Markdown document set | Document-set split |
| AT-32, AT-52 | Section references replaced by document references only. Meaning unchanged | — |
| Version 0.2 | Header and section 1 updated for DEC-20–DEC-26. Closed open items noted | DEC-20–DEC-26 |
| Section 2.2 | OI-02 line closed. Approval gates added for KX-04, KX-10, KX-11, CF-15, PR-05 and M-09 | DEC-22, DEC-23, DEC-24 |
| Increment 2 | Manual card order, board Sort by (standard fields) and display IDs added | DEC-23, DEC-24, DEC-26 |
| Increment 3 | Board Sort by on custom fields and AT-99 added | DEC-21, DEC-24 |
| Increment 4 | Manual RAG rating added | DEC-22 |
| Increments 5–6 | RAG reporting on screen (5) and in CSV and PDFs (6) added | DEC-22 |
| DEC-18 scope boundary | No-migration sentence added | DEC-25 |
| FIX-01, FIX-02 | RAG values in all four states with history, manual orders on both board types added. FIX-01 also adds custom fields used as due date, priority and labels | DEC-21, DEC-22, DEC-23 |
| TEST-01 | AT-91–AT-99 and PR-05, KX-10, KX-11, CF-15, M-09 references added | DEC-21–DEC-24, DEC-26 |
| AT-47 | Superseded in part: no calculated rating; manual RAG and five indicators shown separately | DEC-22 |
| AT-69 | OI-02 condition closed. RAG no-flag bullet added | DEC-22 |
| Section 5.2 index | AT-91–AT-92 (03-access-control) and AT-93–AT-99 added. AT-47 subject revised | DEC-22–DEC-24, DEC-26 |
| Sections 4–5 | "Project field" changed to "project custom field" for the second custom field tier. Meaning unchanged | Brief addendum 2 |

### 6.3 Added requirements

| ID / item | Subject | Decision |
| :---- | :---- | :---- |
| Section 2.2 | Proposed approval gates for RT, CF, RCF and AC-23–AC-27 rules | DEC-16, DEC-17, OI-05 |
| Section 5.2 | Acceptance test index with proposed increments | — |
| AT-54–AT-61 | Configurable field tests (P) | DEC-16 |
| AT-62–AT-66 | Real-time tests (P) | DEC-17 |
| AT-67–AT-69 | Field reporting tests (P) | DEC-16 |
| AT-93–AT-99 | RAG, manual card order, board sort, display ID and DEC-21 custom field tests (P) | DEC-21, DEC-22, DEC-23, DEC-24, DEC-26 |
