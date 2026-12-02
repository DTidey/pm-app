# ADR-0000: Build a project management application, or adopt an existing one

| | |
|---|---|
| **Status** | **Accepted — build** (DEC-20, 2026-12-02; approver to record) |
| **Date** | 2026-12-02 (revised for specification v1.11, DEC-15–DEC-26 and the independent review) |
| **Deciders** | Selected by the requester (DEC-20). Approver name: to record |
| **Related** | ARCHITECTURE.md v0.5 (plan of record for the build); requirements/00–07; 07-decision-register (DEC-15–DEC-26; OI-08 closed by DEC-20) |

## Context

We need an internal Project and Portfolio Management Service. It is hosted on-premises, uses Okta sign-in and serves about 50 contributors and 200–300 portfolio readers, with 20–30 active users at a time. The requirements are in the document set split from the Requirements and Functional Specification v1.11 (requirements/00–07).

The first release covers Kanban (project boards and team boards), portfolio reporting, configurable custom fields and real-time updates (DEC-18). The delivery plan is seven increments (06-delivery-and-acceptance). Building and then maintaining this is still a significant commitment for a fairly small user base.

Earlier drafts of this ADR said that the service replaces Monday.com (and, before it, ClickUp). The specification says that there is no existing tool to migrate from (SC-01, C). This difference was open item OI-01. DEC-25 closed it: no migration is required, and SC-01 stands.

The specification records as C that the internal team builds and maintains the service with AI tools. DEC-15 selected the build stack (FastAPI + React). DEC-20 accepted the build (see Decision). There is no build-vs-buy evaluation, and no evaluation gate applies before Increment 1. The effort estimate for the build is still outstanding (see "Indicative cost of option A"). It is a planning input, not a condition of the decision. (revised 2026-12-02, R-054)

## Decision drivers

> **History.** The decision drivers, options and evaluation plan below were written for a build-vs-buy evaluation. DEC-20 withdrew that evaluation on 2026-12-02. They are kept unchanged as history. Must-have 6 ("No overall health rating") is superseded in part by DEC-22: projects now have a manual RAG rating, and the system still never calculates a health rating.
>
> The earlier Context also said (moved here 2026-12-02, R-054; not an operative gate): "This ADR tests that direction against self-hostable products before Increment 1 starts. If the deciders treat the build decision as already made, they record that here and close the ADR." and "Several open-source project management products can be self-hosted. If one of them meets our must-haves, adopting it may cost less than building, in time to first use and in long-term maintenance. If none does, building is justified, and the evaluation will have sharpened the requirements."

### Must-haves (an option that fails one of these is out)

Each must-have comes from a confirmed (C) requirement or decision. The reference shows where it lives.

1. **Hosting:** runs fully on-premises on Linux, with Docker containers supported. Access only from the organisational network or VPN. No data leaves the organisation (SC-07, 04-non-functional-and-operations).
2. **Identity:** Okta sign-in. Users assigned to the application in Okta are admitted at their first sign-in without a local invitation. Teams, memberships and elevated roles are managed locally, not from Okta groups (SC-06, AU-01–AU-03, AC-01, AC-16).
3. **Configurable fields with organisation-wide reporting:** administrators define custom fields on projects, tasks and risks/issues without a code change. The field types are text, long text, number, date, single-select, multi-select, person, checkbox and URL. Organisation-wide fields must be usable in portfolio filters, reports and exports. Project owners can add fields for their own project (DEC-16, CF-01–CF-03). This is a must-have because limited configurability was a reason for rejecting other tools.
4. **Fixed four-state Kanban:** every board uses the same four columns To Do, In Progress, Blocked and Done. There is a board per project and a team board that combines the team's project tasks with its operational tasks. Each task has exactly one responsible team and can have several equal assignees (SC-02–SC-04, TK-01–TK-03, KB-01–KB-03).
5. **Projects, risks/issues and progress updates:** one combined project list with manual status and task counts per state. Owner, dates, priority, written progress updates and separate risk/issue records (PR-01–PR-04, RI-01).
6. **Portfolio reporting:** the three dashboards and four reports, with on-demand Summary and Detailed PDFs and CSV downloads of every matching permitted record. No overall health rating (02-reporting, RP-01, RP-02, PDF-01, EX-01).
7. **Permissions:** the AC catalogue roles. A **Portfolio viewer** role that reads project overviews, progress updates, risks/issues and task counts only, with no access to task records, boards or discussion, also on direct requests. Organisation-visible projects by default, and restricted projects with person and team grants. Owner-only project management and the project-link rule (03-access-control, AC-01–AC-16).
8. **Collaboration:** comments on tasks. Changes appear for other users viewing the same board, task or project within about 1 second without a manual refresh (CO-01, DEC-17).
9. **Operations:** a small team can run, upgrade, back up and restore it within the confirmed RPO of 24 hours and RTO of 4 business hours (04-non-functional-and-operations).
10. **Licence:** acceptable to legal for internal use. AGPL and similar copyleft licences are normally fine for unmodified internal use, but legal should confirm, and check what happens if we modify the code.

### Strongly wanted

- A documented API that the UI uses and that later integrations can use (DEC-19). External access is deferred, so this is not a first-release gate.
- The proposed engineering contracts can be met or matched: identity keyed only on issuer and subject (ID-01), one server policy boundary (POL-01), safe asynchronous exports (JOB-01–JOB-05).
- The proposed daily-work features: search, My tasks and in-app notifications (01-work-management, FND-01, MY-01, NT-01).
- Accessibility to WCAG 2.2 AA and a polished, responsive UI that users accept (UX-01, 04-non-functional-and-operations).
- An active project with regular releases, security fixes and a credible future.

Not evaluated, because DEC-18 puts them outside the first release: calendar and timeline views, automations, attachments, webhooks and Monday.com import. A product that offers them gains no score for them.

### Cost factors

- Build: development and maintenance effort (see below).
- Buy: licence or support subscription for the needed tier, plus operation, plus any customisation.
- Both: data set-up, training, change management.

## Options

| # | Option | Notes |
|---|---|---|
| A | **Build** the application described in ARCHITECTURE.md | Full control over UX, data model and integrations. Highest cost and risk |
| B | **Adopt Plane** (self-hosted) | Open source (AGPL-3.0), with paid self-hosted tiers. Check which tier includes OIDC, custom properties on the needed record types, reporting and export, and the viewer-only access model |
| C | **Adopt OpenProject** (self-hosted) | Open source (GPL-3.0), with an enterprise edition. Strong on classic project management. Check custom fields, the fixed four-state boards, the viewer-only access model and which edition includes the SSO features |
| D | **Adopt another self-hosted product** (e.g. Huly, Taiga, Leantime) | Include only if it passes a quick check of the must-haves |
| E | **Adopt, then extend** (B, C or D plus our own integration service) | Use the product's API for anything missing (for example portfolio reports) instead of changing its code |

Feature, licence and edition details change often. Each claim must be checked against the vendor's current documentation during the evaluation, not taken from this ADR.

### Indicative cost of option A

Earlier drafts gave rough effort figures for a broader Monday.com-style scope (table, calendar, timeline, automations, public API and webhooks). That scope no longer applies (DEC-18, DEC-19), so those figures are withdrawn.

| Scope | Effort |
|---|---|
| Increments 1–7 (first release, 06-delivery-and-acceptance) | *to estimate by the team* |
| Ongoing maintenance, security updates and support | *to estimate by the team* |

Building also needs design capacity (polish and interaction design for the Kanban and reporting screens) and product ownership. DEC-15 adds the cost of building administration screens and maintaining a TypeScript front end.

## Evaluation plan (withdrawn, DEC-20)

> **Withdrawn.** DEC-20 decided to build without a build-vs-buy evaluation. This plan did not run. It is kept only as history.

Time box: **3 weeks**.

1. **Week 1 — desk check.** Score B, C and any D candidates against the must-haves using current documentation. Drop any that clearly fail. Keep at most two.
2. **Week 2 — hands-on.** Deploy each remaining candidate on a test VM with Docker, connected to a test Okta app. Load representative synthetic data (for example the small fixture profile FIX-01 in 06-delivery-and-acceptance). Configure organisation-wide custom fields and produce a filtered portfolio report with PDF and CSV. Sign in as a Portfolio viewer and try to open task records directly. Test the API with a short script.
3. **Week 3 — users.** 5–10 prospective users (contributors, project owners and portfolio readers) run realistic weekly work in the candidates for a few days and score them. Operations staff test upgrade, backup and restore.

Record results in this table:

| Criterion | Weight | A (build) | B | C | ... |
|---|---|---|---|---|---|
| Must-haves met (yes/no each) | gate | by design | | | |
| User acceptance (user score) | 30% | n/a (estimate) | | | |
| Total cost over 3 years | 25% | | | | |
| Time to first real use | 15% | *to estimate* | | | |
| Operational effort and risk | 15% | | | | |
| Vendor or project health | 10% | n/a | | | |
| Fit for future integrations | 5% | | | | |

## Decision

**Accepted: build (option A).** C, DEC-20: build the service. There is no build-vs-buy evaluation. The requester selected this on 2026-12-02. Approver name: to record. DEC-20 closes open item OI-08.

- Specification v1.11 §13 already records as C that the internal team builds and maintains the service with AI tools.
- DEC-15 selected the build stack (FastAPI + React).
- ARCHITECTURE.md v0.5 is the plan of record for the build.
- Options B–E are not adopted. They were not evaluated.

> **Superseded by DEC-20.** The earlier proposed rule was: "If at least one candidate meets every must-have and scores clearly higher than A on cost and time to first use, adopt it (option B, C or D, possibly with E). Build (option A) only if no candidate meets the must-haves, or if the user-acceptance gap is large enough to justify the extra cost. Record which must-haves failed, because they confirm the core requirements of the build."

## Consequences

**Of the accepted decision (build):**

- ARCHITECTURE.md becomes the plan of record. Increment 1 can start.
- The organisation commits to permanent maintenance capacity, not just a project budget.
- The team must still estimate the effort in "Indicative cost of option A".
- There are no evaluation results to keep as a benchmark, because the evaluation did not run.
- No migration is required (DEC-25), so no contract end date of an existing tool sets a deadline.

> **History (not selected).** If we had adopted a product: ARCHITECTURE.md would have been replaced by a shorter deployment and integration design. DEC-15 and the engineering contracts would have been revisited. Our UX and data model would have been limited by the product's. We would have taken on the product's upgrade cycle and security advisories. In both cases, if OI-01 had found an existing tool in use, its contract end date would have set a deadline.

## Change history

| Date | Change |
|---|---|
| 2026-12-02 | First draft, for architecture v0.2 |
| 2026-12-02 | Revised for specification v1.11 and DEC-15–DEC-19. Must-haves derived from confirmed requirements plus DEC-16 configurable fields. Out-of-scope features (DEC-18) removed from the criteria. Monday.com statements replaced by OI-01. Effort figures for the old scope withdrawn. Evaluation method kept |
| 2026-12-02 | Accepted: build (DEC-20, approver to record). Decision section replaced. The earlier rule is kept in a superseded note. Evaluation plan, drivers and options marked as withdrawn history. Must-have 6 noted as superseded in part by DEC-22. OI-01 reference closed by DEC-25. Consequences rewritten for the build. Related document set to ARCHITECTURE.md v0.4 |
| 2026-12-02 | Independent review, R-054: the evaluation wording in Context moved into the history note under "Decision drivers". Context now states the accepted build and keeps the outstanding effort estimate separate from the decision. Related document set to ARCHITECTURE.md v0.5. Decision and options unchanged |
