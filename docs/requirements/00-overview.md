# Overview

| | |
|---|---|
| **Document** | 00-overview.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.6 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-62, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service product owner |

## 1 Purpose

The Project and Portfolio Management Service is an internal web service for one organisation. It captures projects and manages project and operational tasks. The first delivery priority is to create a project and to manage its tasks on a Kanban board.

The service must be a polished, responsive web application with straightforward maintenance, updates and deployment (SC-08, C — refer to 01-work-management, SC-08).

This document set replaces the single Requirements and Functional Specification v1.11 (13 November 2026). It keeps every requirement ID and its C/P/O marker. It also records the decisions made on 2026-12-02 (DEC-15–DEC-31), on 2026-12-04 (DEC-32 and DEC-33) and on 2026-12-05 (DEC-34–DEC-36). It records the decision DEC-37 of 2026-12-05 and 2026-12-06. It records the decision DEC-38 of 2026-12-06. It records the decision DEC-39 of 2026-12-06. It records the decision DEC-40 of 2026-12-07. It records the decision DEC-41 of 2026-12-07. It records the decision DEC-42 of 2026-12-06 and 2026-12-07. It records the decision DEC-43 of 2026-12-07. It records the decision DEC-44 of 2026-12-07 and 2026-12-08. It records the decision DEC-45 of 2026-12-08. It records the decision DEC-46 of 2026-12-08 and 2026-12-09. It records the decision DEC-47 of 2026-12-11. It records the decisions DEC-48–DEC-61 of 2026-12-14 to 2026-12-29. It records the decision DEC-62 of 2026-12-29. Refer to 07-decision-register. (revised 2026-12-02, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) (revised 2026-12-04, DEC-32) Superseded by DEC-32: "It also records the decisions made on 2026-12-02 (DEC-15–DEC-31, refer to 07-decision-register)." (revised 2026-12-04, DEC-33) Superseded by DEC-33: "and on 2026-12-04 (DEC-32)" (revised 2026-12-05, DEC-34) Superseded by DEC-34: "and on 2026-12-04 (DEC-32 and DEC-33)" (revised 2026-12-05, DEC-35) Superseded by DEC-35: "and on 2026-12-05 (DEC-34)" (revised 2026-12-05, DEC-36) Superseded by DEC-36: "and on 2026-12-05 (DEC-34 and DEC-35)" (revised 2026-12-06, DEC-37) (revised 2026-12-06, DEC-38) (revised 2026-12-06, DEC-39) (revised 2026-12-07, DEC-40) (revised 2026-12-07, DEC-41) (revised 2026-12-07, DEC-42) (revised 2026-12-07, DEC-43) (revised 2026-12-08, DEC-44) (revised 2026-12-08, DEC-45) (revised 2026-12-09, DEC-46) (revised 2026-12-11, DEC-47) (revised 2026-12-29, DEC-62) Superseded by DEC-62: "It records the decision DEC-47 of 2026-12-11. Refer to 07-decision-register."

An independent review (GPT-6.2 Sol, 2026-12-02) raised 55 findings. They were triaged in `work/openai-review-triage.md`, and the requester accepted the triage. Version 0.3 of the document set applies them. The decisions from that review are DEC-28. One accepted risk is recorded (AR-01, refer to 07-decision-register, Independent review). (added 2026-12-02, DEC-28)

The same reviewer re-checked version 0.3 on 2026-12-02 and raised 22 new problems (N-001–N-022). The triage is in `work/openai-recheck-triage.md`, and the requester approved it in full. Version 0.4 of the document set applies it, and the decision from the re-check is DEC-29. External review of the document set is now closed (DEC-29.7). The remaining implementation-detail items are tracked engineering items for the foundation spike and the acceptance tests (refer to 07-decision-register, Re-check of the independent review). (added 2026-12-02, DEC-29)

On 2026-12-02 the requester also accepted the recommendations on open items OI-09 and OI-10. The decision is DEC-30. Version 0.5 of the document set applies it. (added 2026-12-02, DEC-30)

- DEC-30.1: the High findings of the independent review and its re-check join GATE-I2.
- DEC-30.2: PostgreSQL `LISTEN/NOTIFY` is the fan-out of live events. There is no separate live-event service.

On 2026-12-02 the requester answered every remaining open item. The decision is DEC-31. Version 0.6 of the document set records it. (added 2026-12-02, DEC-31)

- DEC-31.1: DEC-01–DEC-14 are selected. DEC-12 (OPT-01) and DEC-13 (OPT-02) are not adopted.
- DEC-31.2: the rules that DEC-31.1 adopts as a whole are C. Separate packets change their markers, one document at a time (refer to 07-decision-register, section 5.10, marker progress). (revised 2026-12-03, DEC-31)
- DEC-31.3: open item OI-04 is closed. There is no Okta API service app. Leaver handling stays manual.
- DEC-31.4: open item OI-05 is closed. The detail rules in its named scope are C. By DEC-37.3, the approver confirmed the extra IDs in its scope note. Their P parts that waited for the confirmation are C. Separate packets change their markers, one document at a time. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "The detail rules in its scope are C." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The P parts of the extra IDs in its scope note stay P until the approver confirms that scope."
- DEC-31.5: development and production use an existing, centrally managed PostgreSQL 17 instance. The service runs no database container. Open items OI-11–OI-14 record what the database service owner must confirm.

On 2026-12-04 the requester answered two questions of packet 008. The decision is DEC-32. (added 2026-12-04, DEC-32)

- DEC-32.1: a retired team gives no access through grants or memberships.
- DEC-32.2: a Portfolio viewer can list and read the teams that are not retired, with the team name and status only.

On 2026-12-04 the requester also answered a question from the ARCHITECTURE.md update for packets 008 and 009. The decision is DEC-33. (added 2026-12-04, DEC-33)

- DEC-33: retiring a team is an access change. It increments the disclosure revision and publishes the `access.changed` event.

On 2026-12-05 the requester answered two follow-ups of the ADR-0008 validation spike. The decision is DEC-34. (added 2026-12-05, DEC-34)

- DEC-34.1: a periodic check recovers each `running` export whose Procrastinate job is not `doing`. No export stays `running` without a live job.
- DEC-34.2: the PDF renderer runs in a separate render container with no network and no secrets.

On 2026-12-05 the requester also decided which run is the second developer's clean-checkout sign-in of the Increment 2 gate. The decision is DEC-35. (added 2026-12-05, DEC-35)

- DEC-35: the 2026-12-05 clean-checkout sign-in of the requester counts as the second developer's run of GATE-I2.P item 3 and DR-02. The approver decides whether the run closes the item.

On 2026-12-05 the requester also decided that the demo slice can start before the Increment 2 gate. The decision is DEC-36. (added 2026-12-05, DEC-36)

- DEC-36: the demo slice can be built and merged to main before GATE-I2 passes. The demo slice is the first usable slice of 06-delivery-and-acceptance without its live part. The demo slice records task activity for task creation and each status change (ACT-01, KX-08). GATE-I2 still applies to the rest of Increment 2.

On 2026-12-05 and 2026-12-06 the requester, David Tidey, answered the approver items of the GATE-I2 evidence record. The decision is DEC-37. (added 2026-12-06, DEC-37)

- DEC-37.1: David Tidey is the approver of DEC-01–DEC-36. David Tidey holds the roles Service product owner, Development technical lead, Identity owner and Information owner.
- DEC-37.2: the GATE-I2.P deferral rule is C. A deferral needs an owner, reason, impact and replacement gate.
- DEC-37.3 and DEC-37.4: the DEC-31.4 scope note is confirmed. AT-16, AT-21, AT-22, AT-24 and AT-70–AT-90 are adopted. A part with a P source stays P.
- DEC-37.5: in four ARCHITECTURE.md bullets, the behaviour stays C and the literal implementation detail is P.
- DEC-37.6 and DEC-37.7: the rationale of DEC-01–DEC-14 is recorded, and the clean-checkout sign-in is closed. DR-01 and DR-02 are Settled.
- DEC-37.8–DEC-37.15: each other High finding of GATE-I2 has an approved option. Where its evidence comes later, it has an approved deferral with a replacement gate.
- DEC-37.16: packets 012 and 013 count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass.

On 2026-12-06 the requester, David Tidey, decided the browser test tool. The decision is DEC-38. The approver is David Tidey. (added 2026-12-06, DEC-38)

- DEC-38: Playwright (`@playwright/test`) is the browser test tool under DEC-11. Its version is pinned exactly, on the 1.65 line. It is a test tool only, and it is not in the application images.
- DEC-38: the scope now is local smoke tests of the sign-in, the demo slice and the browser state after sign-out, with Chromium only.
- DEC-38: the manual clean-checkout run stays the GATE-I2 evidence (DEC-35). Open item OI-16 holds the questions that DEC-38 does not decide, for example a CI job.

On 2026-12-06 the requester, David Tidey, decided the CI job and the Dependabot coverage for the browser smoke test. The decision is DEC-39. The approver is David Tidey. (added 2026-12-06, DEC-39)

- DEC-39: a separate GitHub Actions workflow (`E2E`) runs the smoke test on push to `main` and on manual start only. It never runs on pull requests. It is not a required status check.
- DEC-39: Dependabot covers `e2e/`, that is npm in `/e2e` and the base image of `e2e/Dockerfile`. `@playwright/test` gets patch updates only, on the 1.65 line (DEC-38).
- DEC-39: the manual clean-checkout run stays the GATE-I2 evidence (DEC-35). DEC-39 closes two questions of open item OI-16. The other questions stay open.

On 2026-12-07 the requester, David Tidey, decided what the column change check of KX-04 covers. The decision is DEC-40. The approver is David Tidey. (added 2026-12-07, DEC-40)

- DEC-40: the server's column change check (`409 column_changed`) covers the loaded range of the column and the column total only.
- DEC-40: a reorder only among cards that the client did not load yet gives no `409`. Every matching card still appears once.
- DEC-40 clarifies KX-04 and the paging guarantees for Load more in 01-work-management. It changes no code. Packet 017 implements the behaviour.

On 2026-12-07 the requester, David Tidey, answered the three administration questions of packet 018. The decision is DEC-41. The approver is David Tidey. (added 2026-12-07, DEC-41)

- DEC-41.1: the service refuses to retire a team while the team has a task that is not Done and not archived (`409 team_has_outstanding_work`).
- DEC-41.2: the service refuses the downgrade of the last enabled administrator (`409 last_administrator`). The P proposal of 03-access-control, section 2.7, rule 9 is not adopted.
- DEC-41.3: a retired team has no restore action. DEC-41.3 closes OI-15.
- DEC-41 changes no code. Packet 018 implements the behaviour.

On 2026-12-06 and 2026-12-07 the requester, David Tidey, decided the scope of packet 019 (task detail). The decision is DEC-42. The approver is David Tidey. (added 2026-12-07, DEC-42)

- DEC-42.1: packet 019 builds the task detail page, the task edit with `If-Match`, the responsible team change and assignees. It also builds the assignment notification rows in the database and the route that reads task activity.
- DEC-42.2: a separate packet builds the project-link change (AC-15, AT-17, AT-18).
- DEC-42.3: the status-change and comment notifications of NT-01 are Increment 3 work.
- DEC-42.4: a responsible team change puts the card at the bottom of its current column (KX-04, "its column").
- DEC-42 changes no code. Packet 019 implements the behaviour.

On 2026-12-07 the requester, David Tidey, decided how a task of a retired team moves. The decision is DEC-43. The approver is David Tidey. (added 2026-12-07, DEC-43)

- DEC-43: the service refuses to move a task out of Done while its responsible team is retired (`409 team_retired`). A reorder inside Done stays allowed.
- DEC-43 changes no code now. Packet 023 implements the behaviour.

On 2026-12-07 and 2026-12-08 the requester, David Tidey, decided the scope and the behaviour of packet 024 (My tasks and the project board filters). The decision is DEC-44. The approver is David Tidey. (added 2026-12-08, DEC-44)

- DEC-44.1: packet 024 builds the My tasks page and the project board filters. It also builds the people list of the assignment filter and the filter binding of the column cursor.
- DEC-44.2: Contributors and administrators land on My tasks at `/`. Portfolio viewers keep the project list.
- DEC-44.3: the board text term stays in page memory. The return from the task page restores it. It is never in the page address or the history state.
- DEC-44.4: a hidden or missing filter value gives `422 invalid_reference`.
- DEC-44.5: Clear filters keeps the sort. In manual order, a reorder stays available while filters are active.
- DEC-44.6: My tasks sorts by display ID descending.
- DEC-44.7: suspended people are not filter options, but their tasks still count as assigned. Only administrators can filter by retired teams.
- DEC-44.8: both work origins and no work origin are one My tasks filter with one cursor context.
- DEC-44.9: team board filters, custom field filters, global search, archive inclusion in My tasks and the KX-07 scroll position wait for later packets.
- DEC-44 changes no code. Packet 024 implements the behaviour.

On 2026-12-08 the requester, David Tidey, answered the 17 decisions of the live updates design for Increment 2 (spec 025). The answer was "all A". The decision is DEC-45. The approver is David Tidey. (added 2026-12-08, DEC-45)

- DEC-45.1–DEC-45.6: one WebSocket per browser tab at `/api/v1/live`, with the `websockets` library. The live hub in the API process reads the outbox directly. Increment 2 live does not wait for ADR-0008. The handshake has an `Origin` check and a CSRF token. Board topics carry column events.
- DEC-45.7–DEC-45.13: the 60-second notification poll, the session-end closure and the `change_revision` counter. Also outbox retention, the notification routes, the limits and a summary log line for metrics.
- DEC-45.14 and DEC-45.15: the live scope of Increment 2 is the project board, task detail and assignment notifications. The replacement gates that need team boards move to the increments of their features.
- DEC-45.16: a fix packet makes a team change an access change. It merged in PR #62 (packet 036).
- DEC-45.17: the API process runs the periodic purges until the worker exists.
- DEC-45 changes no code. The build packets of spec 025 implement the design.

On 2026-12-08 and 2026-12-09 the requester, David Tidey, decided the search questions of packet 037 and the operator-write question of packet 036. The decision is DEC-46. The approver is David Tidey. (added 2026-12-09, DEC-46)

- DEC-46.1: indexed text matching for search waits until OI-12 confirms `pg_trgm`. Until then, text matching can use a sequential scan. Display-ID lookups stay indexed.
- DEC-46.2: a term in the canonical UUID form matches nothing.
- DEC-46.3: name and title text matching is "contains", case-insensitive, as in the board text filter.
- DEC-46.4: Increment 4 builds the search archive switch with the archive writes. Increment 2 search shows unarchived records only.
- DEC-46.5: the server access check on every search request is the control for access loss. Two open risks are accepted.
- DEC-46.6: every operator write that changes access is an access change under AC-25 rule 20. Packet 038 builds it. It merged in PR #68.
- DEC-46 changes no code. Packet 037 implements DEC-46.1–DEC-46.5. It merged in PR #66.

On 2026-12-11 the requester, David Tidey, answered the 15 items for the approver of the Increment 2 acceptance check and GATE-I2 review record. The decision is DEC-47. The approver is David Tidey. (added 2026-12-11, DEC-47)

- DEC-47.1, DEC-47.3, DEC-47.6, DEC-47.8–DEC-47.10 and DEC-47.16: new packets for the gaps of the review record. DEC-47.18 lists them.
- DEC-47.2: the R-009 gate follows DEC-45.15. Each AT-106 scenario is due in the increment of its feature.
- DEC-47.4 and DEC-47.5: AT-06 has a team board part in Increment 3. The export parts of AT-133 and AT-130 move to Increment 6.
- DEC-47.7: the packet 033 record holds the Increment 2 part of the AT-136 UX-01 checklist. The AT-31 screen sizes and WCAG 2.2 evaluation are final in Increment 7.
- DEC-47.11: a recorded `E2E` run on the acceptance commit counts as acceptance evidence. OI-16 stays open.
- DEC-47.12 and DEC-47.13: the large-frame behaviour of packet 027 is a P detail. DEC-37.16 applies as written.
- DEC-47.14, DEC-47.15 and DEC-47.17: every new packet comes before packet 033. Packets 028 and 032 run the connected-client test. Increment 3 delivers the KX-07 usable position.
- DEC-47 changes no code.

This section has no paragraph for DEC-48–DEC-61. 07-decision-register, sections 5.27–5.40, records them. (added 2026-12-29, DEC-62)

On 2026-12-29 the requester, David Tidey, answered the 17 decisions of the Increment 4 design (spec 147). Every answer was option A. The decision is DEC-62. The approver is David Tidey. (added 2026-12-29, DEC-62)

- DEC-62.1–DEC-62.4: the project page address, the risk/issue corrections, owner transfer and the visibility route.
- DEC-62.5–DEC-62.9: the archive switch, the archived view, the counts, the archive event and the field limit.
- DEC-62.10–DEC-62.13: the responsible person, the limits, the project history and the restore lock.
- DEC-62.14–DEC-62.17: the RAG exemption, the timeouts, the measurement targets and the viewer field labels.
- DEC-62.18: the design and the build plan of spec 147 are the approved Increment 4 plan. Its design detail stays P.
- DEC-62 changes no code. The Increment 4 build packets implement the design.

Review position (from v1.11): 10 High findings require approved dispositions before Increment 2. A recorded recommendation is not approval or evidence of a completed application test. Refer to 06-delivery-and-acceptance, GATE-I2, and 07-decision-register, the High-finding table. (revised 2026-12-02, R-053) By DEC-30.1, the High findings of the independent review and its re-check also join GATE-I2. Each closes with its document fix and the matching foundation evidence. (added 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "Open item OI-09 asks whether the High findings of the independent review and its re-check also join GATE-I2."

## 2 Scope summary

The scope statements SC-01–SC-08 and the first-release boundaries live in 01-work-management. This section is a summary only.

DEC-18 (C) sets the first-release scope. DEC-21–DEC-26, DEC-28 and DEC-29 (C) refine it (revised 2026-12-02, DEC-28) (revised 2026-12-02, DEC-29). The first release contains:

- **Kanban work management:** one combined project list, a board per project, and team boards that combine the team's project tasks with operational tasks (SC-02). Boards use the four workflow-state columns To Do, In Progress, Blocked and Done (SC-04). Tasks have task discussion (comments).
- **Portfolio reporting:** three dashboards, four reports, Summary and Detailed PDFs, and filtered CSVs (refer to 02-reporting). Each report and mode has a supported export maximum. The service refuses a larger request, and a file is never partial (DEC-28.2, refer to 02-reporting, EX-02). (revised 2026-12-02, R-011, DEC-28) The database keeps export files for 60 minutes (DEC-29.2). (revised 2026-12-02, DEC-29)
- **Configurable fields:** custom fields on projects, tasks and risks/issues, in two tiers (organisation fields and project custom fields). Refer to DEC-16 and 01-work-management, CF-01–CF-14.
- **Real-time updates:** changes by one user appear for other users on the same board, task or project within about 1 second. Refer to DEC-17 and 01-work-management, RT-01–RT-07. Dashboards and reports refresh on load and on Refresh, with no "new changes" hint (DEC-28.7). (revised 2026-12-02, R-016, DEC-28) A live event only tells the browser what changed. The browser then reads the new data through the normal API, under the normal access rules. After a reconnect, the browser reads its open views again (DEC-29.1). (revised 2026-12-02, DEC-29)
- **Manual RAG rating:** the project owner or an administrator rates a project Red, Amber or Green with a short reason. Portfolio reporting shows, filters and exports it. The system never calculates a health rating or score. The five attention indicators stay separate. Refer to DEC-22 and 01-work-management, PR-02, PR-05.
- **Manual card order:** users reorder cards within a column by drag and drop or by non-drag actions. Each board keeps its own order. Refer to DEC-23 and 01-work-management, KX-04, KX-10.
- **Board sorting:** boards offer a temporary Sort by choice, including custom fields. The choice is not saved. Drag to reorder is off while a sort is active. Report tables, dashboards, My tasks and search keep their own sort rules. Refer to DEC-24 and 01-work-management, KX-11, CF-15.
- **Readable task IDs** such as `T-1042` (DEC-26, refer to 01-work-management, KX-02, FND-01).
- **Okta sign-in** with local roles (SC-06, refer to 04-non-functional-and-operations and 03-access-control).
- **An internal, documented, versioned JSON API** that the web UI uses (DEC-19). External access for other programs is deferred. The documented boundary is OpenAPI for HTTP plus a small schema for live messages (refer to 07-decision-register, DEC-19 interpretation note). (revised 2026-12-02, R-050, DEC-29)

Not in the first release:

| Item | Basis |
|---|---|
| Calendar, timeline/Gantt and other view types | DEC-18 (C) |
| Automations | DEC-18 (C) |
| Formula and relation fields | DEC-18 (C) |
| Task dependencies | DEC-18 (C), also not requested in v1.11 |
| File attachments | DEC-18 (C), also not requested in v1.11 |
| Recurring items | DEC-18 (C) |
| Time tracking and timesheets | DEC-18 (C), v1.11 first-release boundaries |
| Forms | DEC-18 (C) |
| Email notifications (and push) | DEC-18 (C), DEC-03 |
| A PWA | DEC-18 (C) |
| Saved personal views | Already C out of scope in v1.11, restated in DEC-18 |
| Migration or import from any existing tool | DEC-25 (C): no migration is required. SC-01 stands ("no existing tool to migrate from"). Also excluded by DEC-18 (revised 2026-12-02, DEC-25) |
| External API access (personal access tokens, service accounts, scopes, webhooks, published client libraries) | DEC-19 (C): deferred until after the first release |
| Dashboard and report "new changes — Refresh" hint | DEC-28.7 (C). RP-08 is withdrawn (added 2026-12-02, R-016) |
| More than one API replica (deploys without downtime) | DEC-28.6 (C): one API replica. A deploy causes a brief downtime outside working hours (added 2026-12-02, R-043) |
| Replay of missed live events after a reconnect | DEC-29.1 (C): the browser reads its open views again instead (added 2026-12-02, DEC-29) |
| Named portfolios | v1.11 first-release boundaries: deferred |
| Budgets, resource planning, external guests and other integrations | v1.11 first-release boundaries |
| Calculated overall health ratings or scores, historical comparisons and scheduled reporting | v1.11 first-release boundaries. The manual RAG rating is in scope (DEC-22). The system never calculates a rating or score (revised 2026-12-02, DEC-22) |
| Built-in task due dates, task priority and labels | v1.11 first-release boundaries (not requested). Custom date, single-select and multi-select fields can record them, with no attention flags, deadline reminders or notifications (DEC-21) |

## 3 Document map

| File | Contents | Owner role |
|---|---|---|
| `00-overview.md` (this document) | Purpose, scope summary, document map, status legend, audience summary, glossary and the shared numbered references list | Service product owner |
| `01-work-management.md` | Scope statements (SC-xx) and first-release boundaries.<br>Projects, progress, risks and issues, tasks and boards, shared records and archives.<br>Conceptual data model, journeys, write operations, Kanban interaction (KX).<br>Finding and following work (FND, MY, NT, BK, ON, ACT), publication and lifecycle (PUB, LIF, OPT), validation and field limits.<br>New: configurable fields (CF-xx) and real-time behaviour (RT-xx) | Service product owner |
| `02-reporting.md` | Dashboards, metrics, reports, PDF and CSV outputs, layouts and field mappings (DB, DASH, M, RP, PDF, FL, EX, CR). New: custom fields in reporting (RCF-xx) | Service product owner |
| `03-access-control.md` | Canonical permission catalogue (AC-01–AC-22), visibility rules (VS, D-02, D-03), audience and role decisions, access acceptance tests. New: AC-23–AC-29 for custom fields, live events, write-time authority and client purge, and access tests from AT-70 (including AT-91, AT-92 and AT-100–AT-111) (revised 2026-12-02, DEC-28, N-013) | Service product owner + security |
| `04-non-functional-and-operations.md` | Okta sign-in and user lifecycle (AU), session and offboarding policy, quality requirements, operating targets and recovery.<br>Responsive behaviour, accessibility, browsers and time display, OPS-01–OPS-04, SES-01 policy level (revised 2026-12-02, R-012, R-039) | Service owner |
| `../ARCHITECTURE.md` (Draft v0.8) and `../adr/` | Application architecture and technology, Linux deployment, engineering contracts (ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, SES-01 implementation, CSP-01, LOCAL-01, LOCAL-02). Engineering items for the foundation spike (DEC-29.7). Architecture decision records, including ADR-0000 (build vs buy, accepted as build by DEC-20) and ADR-0008 (job queue) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) | Technical lead |
| `06-delivery-and-acceptance.md` | Implementation sequence and increments, first usable slice, functional acceptance tests (AT-01–AT-13, AT-25–AT-37, AT-40, AT-42, AT-44–AT-53, new AT-54–AT-69, AT-93–AT-99 and AT-120–AT-139), DEV-01–DEV-04, fixtures FIX-01–FIX-03, TEST-01, DOC-01 | Development lead |
| `07-decision-register.md` | Decision table, High findings for the Increment 2 gate (the gate itself is in 06), DEC-01–DEC-62, accepted risks (AR-xx), open items OI-01–OI-16.<br>Deployment responsibilities, all 44 finding dispositions, the record of the independent review and its re-check, and the revision ledger (revised 2026-12-02, R-053, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) (revised 2026-12-04, DEC-32) Superseded by DEC-32: "DEC-01–DEC-31" (revised 2026-12-04, DEC-33) Superseded by DEC-33: "DEC-01–DEC-32" and "OI-01–OI-14" (revised 2026-12-05, DEC-34) Superseded by DEC-34: "DEC-01–DEC-33" (revised 2026-12-05, DEC-35) Superseded by DEC-35: "DEC-01–DEC-34" (revised 2026-12-05, DEC-36) Superseded by DEC-36: "DEC-01–DEC-35" (revised 2026-12-06, DEC-37) Superseded by DEC-37: "DEC-01–DEC-36" (revised 2026-12-06, DEC-38) Superseded by DEC-38: "DEC-01–DEC-37" and "OI-01–OI-15" (revised 2026-12-06, DEC-39) Superseded by DEC-39: "DEC-01–DEC-38" (revised 2026-12-07, DEC-40) Superseded by DEC-40: "DEC-01–DEC-39" (revised 2026-12-07, DEC-41) Superseded by DEC-41: "DEC-01–DEC-40" (revised 2026-12-07, DEC-42) (revised 2026-12-07, DEC-43) Superseded by DEC-42 and DEC-43: "DEC-01–DEC-41" (revised 2026-12-08, DEC-44) Superseded by DEC-44: "DEC-01–DEC-43" (revised 2026-12-08, DEC-45) Superseded by DEC-45: "DEC-01–DEC-44" (revised 2026-12-09, DEC-46) Superseded by DEC-46: "DEC-01–DEC-45" (revised 2026-12-11, DEC-47) Superseded by DEC-47: "DEC-01–DEC-46" (revised 2026-12-29, DEC-62) Superseded by DEC-62: "DEC-01–DEC-47" | Service product owner |

There is no `05` file. Number 05 is the architecture (`ARCHITECTURE.md` and `docs/adr/`). The gap is intentional. It keeps the requirement documents in reading order and shows where the architecture fits.

Each requirement lives in exactly one document. Other documents refer to it by document name and ID, for example "see 03-access-control, AC-04".

## 4 Requirement status legend

Every requirement carries one of these markers. Some carry two (for example "C / P"), with each part labelled.

| Status | How to use this document set |
|---|---|
| C · Confirmed | An explicit user decision, including the accepted permissions model. Implement and verify these behaviours. |
| P · Proposed | A functional default or engineering interpretation for review. It is not an additional user-approved requirement. |
| O · Open | A configuration or design input still needed. No value or technology choice is implied. |

Decisions DEC-01–DEC-62 are C. DEC-31.4 closed OI-05 on 2026-12-02. Separate packets change the markers of the approved rules in 7 parts, one document at a time. Part 1 applies them to this document and to 07-decision-register (refer to 07-decision-register, section 5.10, marker progress). (revised 2026-12-02, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) (revised 2026-12-03, DEC-31) (revised 2026-12-04, DEC-32) (revised 2026-12-04, DEC-33) (revised 2026-12-05, DEC-34) (revised 2026-12-05, DEC-35) (revised 2026-12-05, DEC-36) (revised 2026-12-06, DEC-37) (revised 2026-12-06, DEC-38) (revised 2026-12-06, DEC-39) (revised 2026-12-07, DEC-40) (revised 2026-12-07, DEC-41) (revised 2026-12-07, DEC-42) (revised 2026-12-07, DEC-43) (revised 2026-12-08, DEC-44) (revised 2026-12-08, DEC-45) (revised 2026-12-09, DEC-46) (revised 2026-12-11, DEC-47) (revised 2026-12-29, DEC-62)

Until all 7 parts are applied: (added 2026-12-03, DEC-31)

- A document whose part is still to do keeps its old markers.
- A glossary part that a DEC decides directly is C, even when its owning document still shows P. Parts 2–7 align the owning documents. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The later parts align the owning documents."
- 07-decision-register, DEC-31, is the record of the decision.
- By DEC-37.3, the approver confirmed the extra IDs in the DEC-31.4 scope note on 2026-12-05. Their P parts that waited for the confirmation are C. A part whose own source rule is P stays P. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The P parts of the extra IDs in the DEC-31.4 scope note stay P until the approver confirms that scope."

> Superseded by DEC-31 (marker part 1): "A separate packet changes the markers of the approved rules in this document set. Until then, the markers stay as they are, and 07-decision-register, DEC-31, is the record of the decision."

> Superseded by DEC-31: "Decisions DEC-15–DEC-30 are C. The detailed rules that implement them are P until they are approved (refer to 07-decision-register, OI-05)."

> Superseded by DEC-32: "Decisions DEC-01–DEC-31 are C."

> Superseded by DEC-33: "Decisions DEC-01–DEC-32 are C."

> Superseded by DEC-34: "Decisions DEC-01–DEC-33 are C."

> Superseded by DEC-35: "Decisions DEC-01–DEC-34 are C."

> Superseded by DEC-36: "Decisions DEC-01–DEC-35 are C."

> Superseded by DEC-37: "Decisions DEC-01–DEC-36 are C."

> Superseded by DEC-38: "Decisions DEC-01–DEC-37 are C."

> Superseded by DEC-39: "Decisions DEC-01–DEC-38 are C."

> Superseded by DEC-40: "Decisions DEC-01–DEC-39 are C."

> Superseded by DEC-41: "Decisions DEC-01–DEC-40 are C."

> Superseded by DEC-42 and DEC-43: "Decisions DEC-01–DEC-41 are C."

> Superseded by DEC-44: "Decisions DEC-01–DEC-43 are C."

> Superseded by DEC-45: "Decisions DEC-01–DEC-44 are C."

> Superseded by DEC-46: "Decisions DEC-01–DEC-45 are C."

> Superseded by DEC-47: "Decisions DEC-01–DEC-46 are C."

> Superseded by DEC-62: "Decisions DEC-01–DEC-47 are C."

A requirement changed on 2026-12-02 ends with "(revised 2026-12-02, DEC-nn)". A change for a finding of the independent review ends with "(revised 2026-12-02, R-nnn)" or "(added 2026-12-02, R-nnn)". A change from the re-check ends with "(revised 2026-12-02, N-nnn, DEC-29)", "(revised 2026-12-02, R-nnn, DEC-29)" or the "added" form. (revised 2026-12-02, DEC-29) Confirmed text that a decision supersedes stays visible in a "Superseded by DEC-nn" note.

## 5 Audience summary

The rules for each audience are in 03-access-control (AC-01–AC-29 and the audience and role decisions). This table only introduces the audiences.

| Audience | Who | Summary | Rules |
|---|---|---|---|
| Portfolio viewer | About 200–300 people who read the portfolio (C) | Every assigned Okta user receives this role at first sign-in. Viewers read permitted project overviews, project details, progress updates, risks/issues and project task counts. They cannot read task records, discussions or boards. They cannot write business data. | 03-access-control, AC-01, AC-02 |
| Contributor | About 50 people who create projects and manage tasks (C) | A service administrator grants this role locally. Contributors create projects and tasks, edit tasks, move cards and comment, within visibility rules. | 03-access-control, AC-05–AC-09, AC-17, AC-18 |
| Service administrator | Number to record | Administrators manage local users, roles, teams and memberships. They have global project management authority. They define organisation fields. | 03-access-control, AC-16, AC-23–AC-26 |
| Project owner | A Contributor or administrator who owns a project | Ownership is a project relationship, not an application role. The creator is the initial owner. The owner manages the standard project fields, progress updates, risks/issues, access grants and archive. The owner also defines the project's own project custom fields (DEC-16) and sets the project's RAG rating (DEC-22). | 03-access-control, AC-05, AC-10–AC-13, AC-23–AC-26 |

About 20–30 users are active at the same time across both groups (C). Refer to 04-non-functional-and-operations for load and performance targets.

## 6 Glossary

The first block is the v1.11 glossary. The second block adds terms for the 2026-12-02 decisions.

| Term / basis | Meaning |
|---|---|
| Active project · C | A project whose manual lifecycle status equals Active. Active is one of five confirmed labels. |
| Open project · C | A project whose lifecycle is Planned, Active or On Hold. Archive state is a separate condition. |
| Unarchived record · C for the archive write locks (LIF-01, LIF-02, DEC-04)<br>P for the parent/child archive rules (D-06)<br>and a terminology clarification (revised 2026-12-03, DEC-31) | A project/task whose own archive flag is clear. Do not use Active as a synonym. Superseded by DEC-31: "P for archive mechanics". |
| Current board scope · C for the board filters and the Done display (KX-03, KX-05, DEC-03, DEC-04), and the C parts of the visibility evaluation (AC-04)<br>P for the parent/child archive rules (D-06), and the additive routes and project inheritance of the visibility evaluation (AC-04) (revised 2026-12-03, DEC-31) (revised 2026-12-04, DEC-31) | The selected board/filter population under approved archive and visibility rules. It is not a lifecycle status. Superseded by DEC-31: "Current board scope · P". Superseded by DEC-31: "P for the parent/child archive rules (D-06) and the visibility evaluation (AC-04)". |
| Enabled profile · C (local suspension, DEC-09) (revised 2026-12-03, DEC-31) | A local user profile that is not suspended. It is separate from role, Okta assignment and session validity. Superseded by DEC-31: "P terminology for existing lifecycle proposal". |
| Active concurrent user · P measurement definition | A user who generates representative application activity during a workload measurement, not merely an idle signed-in session. |
| Responsible team · C | The single team accountable for a task. It is distinct from the people assigned to the task. |
| Assignee · C | A person assigned to a task. Multiple assignees have equal responsibility. Assignment does not grant visibility or a Contributor role. |
| Accountable project owner · C | The project's owner relationship, which carries the agreed owner-only actions. It is not an application-wide role. |
| Risk or issue responsible person · C field and permission rule (DEC-10, AC-11, DEC-31.1) (revised 2026-12-03, DEC-31) | The optional person recorded against a risk/issue (DEC-10). The person has no extra edit authority (03-access-control, AC-11). DEC-31.1 does not adopt the GI-03 option (DEC-12). Superseded by DEC-31: "P field/permission proposal" and "Any extra edit authority requires the GI-03 decision." |
| Outstanding task · C for the state set (DEC-10, 02-reporting field mapping `unassigned_outstanding`: state not Done)<br>P for the archive scope (D-06) (revised 2026-12-03, DEC-31) | A task in To Do, In Progress or Blocked, under the report's eligible archive/filter scope. Superseded by DEC-31: "P calculation definition". |
| Unresolved risk or issue · C (DEC-10) (revised 2026-12-03, DEC-31) | A record whose risk status is Open or In Progress (DEC-10). Do not confuse Open with project lifecycle grouping. Superseded by DEC-31: "Unresolved risk or issue · P" and "A record in the proposed Open/In Progress risk-status set." |
| Current-position report · C | A report over current retained records at generation time. It does not reconstruct past portfolio/team states. Audit history is a separate purpose. |
| Finding disposition · P process definition | The state of review remediation. It does not replace the C/P/O basis of the requirement or constitute user approval. |

Added 2026-12-02:

| Term / basis | Meaning |
|---|---|
| Column · C (SC-04) | A workflow-state column on a Kanban board: To Do, In Progress, Blocked or Done. A user-defined data item is a custom field, never a column. |
| Custom field · C (DEC-16) | A user-defined data item attached to projects, tasks or risks/issues. It lets the service hold new data without a code change. It has one of the first-release field types (CF-03). |
| Organisation field · C (DEC-16) | A custom field that a service administrator defines. It targets one record type and applies to every record of that type. Portfolio filters, reports and exports can use it. |
| Project custom field · C (DEC-16) | A custom field that a project's owner or an administrator defines for that project's tasks or risks/issues. Do not confuse it with the standard project fields that AC-10 refers to (name, dates, status and similar). |
| Field key · C (CF-04, DEC-31.4) (revised 2026-12-03, DEC-31) | The stable identifier of a custom field. The system generates it, and it never changes. The API and CSV use it (CSV column `cf_<key>`). The label can change. Superseded by DEC-31: "Field key · P (CF-04)". |
| Retired field · C (CF-09, DEC-31.4) (revised 2026-12-03, DEC-31) | A custom field that is hidden from forms, cards, filters and new reports. The system keeps its stored values. The system never hard-deletes it, and it is possible to restore it. Superseded by DEC-31: "Retired field · P (CF-09)". |
| Live update · C (DEC-17), detail C (RT-02–RT-07, DEC-31.4)<br>detail C (the RT-02 client purge, the RT-03 editor exceptions and the RT-07 clearing of queued updates, AC-29, DEC-37.3) (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "detail P (the RT-02 client purge and the RT-03 editor exceptions, which wait for AC-29)" and "detail P (the RT-07 clearing of queued updates, which waits for AC-29)" | A change that the server pushes to other users who view the same board, task or project, within about 1 second, without a manual refresh. Dashboards and reports do not update live. The server sends an invalidation event, and the browser reads the new data through the API (DEC-29.1). (revised 2026-12-02, DEC-29) Superseded by DEC-31: "detail P (RT-02–RT-07)" and "detail P (the client purge parts of RT-02 and RT-07, which wait for AC-29)" and "detail P (the RT-07 clearing of queued updates and of every open tab, which waits for AC-29)". |
| Disclosure revision · C (JOB-04, DEC-08) (revised 2026-12-03, DEC-31) | One organisation-wide counter. Changes that can alter what a user can read increment it. Export jobs capture it and recheck it before publication and download. Live subscriptions recheck access when it changes (AC-27, DEC-31.4). Superseded by DEC-31: "Disclosure revision · P (JOB-04)". |
| RAG rating · C (DEC-22), detail C (PR-05, DEC-31.4), detail P (the P part of the PR-02 RAG row) (revised 2026-12-03, DEC-31) | A manual project rating: Red, Amber or Green, or Not rated. The project owner or an administrator sets it with a short reason. It is a standard project field (AC-10). The system never calculates it and never combines it with the five attention indicators. Superseded by DEC-31: "detail P (PR-02, PR-05)". |
| Manual order · C (DEC-23), detail C (KX-04 by DEC-04, KX-10 by DEC-31.4) (revised 2026-12-03, DEC-31) | The order of cards within a column that users set by drag and drop or by non-drag Move actions. Each board has its own manual order. It is the default board order. Superseded by DEC-31: "detail P (KX-04, KX-10)". |
| Board sort · C (DEC-24), detail C (KX-11, CF-15, DEC-31.4) (revised 2026-12-03, DEC-31) | A temporary Sort by choice on a board, by a standard field or a sortable custom field. It is not saved per user. Drag to reorder is off while it is active. When a user clears it, the board returns to the manual order. Superseded by DEC-31: "detail P (KX-11, CF-15)". |
| Accepted risk · C (DEC-28.4) | A known risk that the requester decided to accept, not to fix. It is not a defect. Accepted risks have IDs AR-nn and are in 07-decision-register. (added 2026-12-02, R-032) |
| Invalidation event · C (DEC-29.1), detail C (AC-27, RT-02, RT-07, DEC-31.4)<br>detail P (the 5-second value in AC-27)<br>detail C (the purge parts of AC-27 rules 15 and 19, RT-02 and RT-07, AC-29, DEC-37.3) (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "detail P (the purge parts of AC-27 rules 15 and 19, RT-02 and RT-07, which wait for AC-29)" | A live event that carries only identifiers and a coarse change type, for example "task T changed", "task T left this board" or "board B column C changed". It never carries field values. It goes only to users who are entitled to read the task. The browser then reads the data through the normal API, which applies the access rules. (added 2026-12-02, DEC-29) Superseded by DEC-31: "detail P (AC-27, RT-02, RT-07)" and "detail P (the 5-second value in AC-27, and the client purge parts of RT-02 and RT-07, which wait for AC-29)". |
| Export file store · C (DEC-29.2), detail C (JOB-03, DEC-08)<br>detail P (the JOB-03 time limits from the JOB-02 benchmark, and the database roles of open item OI-12) (revised 2026-12-03, DEC-31) | The PostgreSQL table that holds finished export files (PDF and CSV) for 60 minutes. The job stores the file and marks itself done in one transaction. Expiry deletes the row. There is no file volume for exports. (added 2026-12-02, DEC-29) Superseded by DEC-31: "detail P (JOB-03)". |

## 7 References

This is the one shared numbered references list for the document set. Other documents cite these numbers, for example [11]. Numbers never change.

Sources [1]–[34] were checked on 13 November 2026 for v1.11. Sources [5]–[9], [12], [26], [31] and [33] are withdrawn because DEC-15 replaces Django and HTMX. Source [10] is kept, because Tailwind CSS is retained. (revised 2026-12-02, R-053) They keep their numbers so that old citations stay unambiguous. Sources [35]–[42] were added on 2026-12-02. Their check date is to record.

A source supports technical facts only. A component or architecture selection remains Proposed unless a decision approves it.

### Identity and application design (v1.11 section 31)

[1] Okta — Redirect vs. embedded authentication. https://developer.okta.com/docs/concepts/redirect-vs-embedded/

[2] Okta — Validate ID tokens. https://developer.okta.com/docs/guides/validate-id-tokens/main/

[3] Okta — OpenID Connect and OAuth 2.0 overview. https://developer.okta.com/docs/api/openapi/okta-oauth/guides/overview

[4] Okta Support — OpenID Connect application sessions and Okta sessions. https://support.okta.com/help/s/article/differences-between-openid-application-session-and-okta-sessions-and-how-to-end-them

[5] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django — Supported versions and release roadmap.

[6] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django — Installation prerequisites and supported Python versions.

[7] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django — Customising authentication and object permissions.

[8] Withdrawn by DEC-15 (Django/HTMX specific). Was: HTMX — Documentation.

[9] Withdrawn by DEC-15. With Vite, the Tailwind CSS Vite plugin replaces the stand-alone CLI (refer to [41]). Was: Tailwind CSS — CLI and static stylesheet generation.

[10] Tailwind CSS — Browser compatibility. (Kept: Tailwind CSS is retained under DEC-15.) https://tailwindcss.com/docs/compatibility

### Deployment and product standards (v1.11 section 32)

[11] Docker — Compose in production. https://docs.docker.com/compose/how-tos/production/

[12] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django — Deployment using Gunicorn.

[13] Canonical — Ubuntu release cycle and support. https://ubuntu.com/about/release-cycle

[14] PostgreSQL — Versioning and support policy. https://www.postgresql.org/support/versioning/

[15] PostgreSQL — SQL dump backups. https://www.postgresql.org/docs/current/backup-dump.html

[16] Okta — Org and custom authorization servers. https://developer.okta.com/docs/concepts/auth-servers/

[17] Okta — OIDC application integration settings. https://help.okta.com/en-us/Content/Topics/Apps/Apps_App_Integration_Wizard_OIDC.htm

[18] W3C — Web Content Accessibility Guidelines 2.2. https://www.w3.org/TR/WCAG22/

[19] W3C — Understanding dragging movements criterion 2.5.7. https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html

[20] PostgreSQL — Date and time types. https://www.postgresql.org/docs/current/datatype-datetime.html

[21] Docker — Persistent volumes. https://docs.docker.com/engine/storage/volumes/

[22] PostgreSQL — Filesystem backup requirements. https://www.postgresql.org/docs/current/backup-file.html

[23] Tailwind CSS — Responsive design. https://tailwindcss.com/docs/responsive-design

[24] GitHub Docs — Responsible use of Copilot agents and human review. https://docs.github.com/en/copilot/responsible-use/agents

### Additional primary sources (v1.11 section 39)

[25] OpenID Connect Core — stable subject and issuer identity, and UserInfo validation. https://openid.net/specs/openid-connect-core-1_0.html

[26] Withdrawn by DEC-15 (Django/HTMX specific). Was: mozilla-django-oidc — user lookup and creation defaults.

[27] Gunicorn — worker timeout semantics. https://gunicorn.org/reference/settings/

[28] PostgreSQL 17 — SELECT and SKIP LOCKED queue use. https://www.postgresql.org/docs/17/sql-select.html (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "PostgreSQL 18 — SELECT and SKIP LOCKED queue use. https://www.postgresql.org/docs/18/sql-select.html". The check date of the new URL is to record.

[29] WeasyPrint — rendering security and resource risks. https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security

[30] CourtBouillon — WeasyPrint v68 fetcher security change. https://www.courtbouillon.org/blog/00061-weasyprint-68/

[31] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django 5.2 — session expiry behaviour.

[32] Dex — built-in local connector. https://dexidp.io/docs/connectors/local/

[33] Withdrawn by DEC-15 (Django/HTMX specific). Was: Django — annual release cycle announced 10 August 2026.

[34] Canonical — Ubuntu 26.04 LTS release notes. https://documentation.ubuntu.com/release-notes/26.04/

### Added 2026-12-02 for DEC-15 and the architecture

[35] FastAPI — Documentation. https://fastapi.tiangolo.com/

[36] React — Documentation. https://react.dev/

[37] Vite — Documentation. https://vite.dev/

[38] Authlib — Documentation. https://docs.authlib.org/

[39] Procrastinate — Documentation. https://procrastinate.readthedocs.io/

[40] SQLAlchemy 2.1 — Documentation. https://docs.sqlalchemy.org/en/21/ (revised 2026-12-04, packet 004) Superseded by packet 004: "SQLAlchemy 2.0 — Documentation. https://docs.sqlalchemy.org/en/20/"

[41] Tailwind CSS v4 — Documentation. https://tailwindcss.com/docs

[42] arq — maintenance-only notice (GitHub issue 510). https://github.com/python-arq/arq/issues/510

## 8 Changes from specification v1.11

| What | Came from (v1.11) | Change |
|---|---|---|
| Purpose | Title page, SC-08 | Moved here. Rewritten as a summary. SC-08 itself stays in 01-work-management |
| Scope summary | Section 1 (SC-xx, first-release boundaries) | New summary that reflects DEC-18 and DEC-19. The SC statements stay in 01-work-management. Version 0.2: added manual RAG rating (DEC-22), manual card order (DEC-23), board sorting (DEC-24) and readable task IDs (DEC-26). Replaced the Monday.com import row with "no migration" (DEC-25). Revised the health-rating row (DEC-22). Added the built-in due date, priority and labels row (DEC-21) |
| Document map | — | New |
| Status legend (C/P/O) | Section 1 table | Moved here. "How to use this document" now refers to the document set. Version 0.2: decision range extended to DEC-26 |
| Purpose, document map, audience summary | — | Version 0.2: decision range DEC-15–DEC-26, ARCHITECTURE.md v0.4, ADR-0000 accepted as build (DEC-20), new tests AT-91–AT-99, owner sets RAG (DEC-22) |
| Audience summary | Sections 4 and 19 | New summary. The rules stay in 03-access-control |
| Glossary | Section 39 | Moved here unchanged. Added: column, custom field, organisation field, project custom field, field key, retired field, live update, disclosure revision (DEC-16, DEC-17, CF-04, CF-09, JOB-04). Version 0.2 added: RAG rating, manual order, board sort (DEC-22, DEC-23, DEC-24) |
| References [1]–[24] | Sections 31, 32 | Moved here into one shared list. Escapes removed |
| References [25]–[34] | Section 39 | Moved here into the shared list |
| References [5]–[9], [12], [26], [31], [33] | Sections 31, 32, 39 | Marked "Withdrawn by DEC-15". Numbers kept. [10] (Tailwind browser compatibility) kept, because Tailwind CSS is retained |
| References [35]–[42] | — | Added for DEC-15 (FastAPI, React, Vite, Authlib, Procrastinate, SQLAlchemy 2.0, Tailwind CSS v4, arq notice) |
| Source introductions | Sections 31, 39 introductory text | Condensed into the introduction of section 7 |
| Version line, purpose | — | Version 0.3: decision range DEC-15–DEC-28. Added the independent review paragraph (DEC-28). The GATE-I2 pointer now names 06-delivery-and-acceptance (R-053) |
| Scope summary | — | Version 0.3: supported export maximum (R-011, DEC-28.2) and no dashboard "new changes" hint (R-016, DEC-28.7). Added rows for the withdrawn hint and the single API replica (R-043, DEC-28.6) to the "not in the first release" table |
| Document map | — | Version 0.3: ARCHITECTURE.md v0.5. New IDs AC-28, AC-29, OPS-03, OPS-04, AT-100–AT-139. 07 row lists DEC-28, accepted risks and the independent review. The gate is located in 06 (R-053) |
| Status legend | — | Version 0.3: decision range extended to DEC-28. Change markers for review findings (R-nnn) added |
| Glossary | — | Version 0.3 added: accepted risk (DEC-28.4, R-032) |
| References introduction and [10] | — | Version 0.3: the withdrawn range corrected to [5]–[9]. [10] is kept, as its entry already said. The [10] URL joined to its entry (R-053) |
| Version line, purpose | — | Version 0.4: decision range DEC-15–DEC-29. Added the re-check paragraph and the closure of external review (DEC-29.7). Review position points to OI-09 |
| Scope summary | — | Version 0.4: invalidation-only live events and refetch after reconnect (DEC-29.1). Export files kept in the database for 60 minutes (DEC-29.2). DEC-19 boundary wording (R-050). Added the "replay of missed live events" row to the "not in the first release" table |
| Document map | — | Version 0.4: ARCHITECTURE.md Draft v0.6 with the engineering items for the foundation spike. 07 row lists DEC-29 and the re-check |
| Status legend | — | Version 0.4: decision range extended to DEC-29. Change markers for re-check items (N-nnn) added |
| Glossary | — | Version 0.4 added: invalidation event (DEC-29.1), export file store (DEC-29.2). Live update entry revised (DEC-29.1) |
| Version line, purpose | — | Version 0.5: decision range DEC-15–DEC-30. Added the DEC-30 paragraph. Review position records DEC-30.1, with the OI-09 text kept in a "Superseded by DEC-30" note |
| Document map, status legend | — | Version 0.5: ARCHITECTURE.md Draft v0.7. 07 row and status legend list DEC-30 |
| Purpose, document map, status legend, reference [28] | — | Version 0.6: DEC-31 paragraph. ARCHITECTURE.md Draft v0.8. 07 row lists DEC-01–DEC-31 and OI-01–OI-14. Status legend records DEC-31. Reference [28] points to PostgreSQL 17 (DEC-31.5) |
| DEC-31 bullets, status legend, glossary | — | Version 0.6, DEC-31 marker part 1 of 7:<br>- P to C, because a DEC decides them directly: risk or issue responsible person (DEC-10, AC-11, DEC-31.1), unresolved risk or issue (DEC-10), enabled profile (DEC-09), field key and retired field (DEC-31.4), disclosure revision (DEC-08).<br>- P to C for the detail part: live update, manual order, board sort, invalidation event, RAG rating (PR-05) and export file store.<br>- Split into C and P parts: unarchived record and current board scope. Their P parts wait for D-06 or AC-04.<br>- Parts that stay P: the PR-02 RAG row P part, and the JOB-03 time limits and roles.<br>- Also P: the 5-second value in AC-27, and the client purge parts of RT-02, RT-03, RT-07 and AC-27 (AC-29). The RT-07 sign-out clearing in every tab is C (DEC-29.5).<br>- Outstanding task: the state set is C (DEC-10 field mapping). The archive scope stays P (D-06).<br>- Unchanged P: active concurrent user and finding disposition. No DEC adopts them.<br>- The old markers and words are in "Superseded by DEC-31" notes.<br>- The DEC-31 bullets and the status legend point to the marker progress in 07.<br>- The DEC-31.4 bullet and the status legend say that the P parts of the extra scope-note IDs stay P until the approver confirms the scope |
| DEC-31 bullets, glossary | — | Version 0.6, DEC-31 consistency pass, after parts 1–7: the glossary row "Current board scope" has the C parts of AC-04 as C. The P part is the additive routes and project inheritance. The DEC-31 bullet names parts 2–7. Old text kept in "Superseded by DEC-31" notes |
| Reference [40] | — | Version 0.6, packet 004 (2026-12-04): reference [40] links the SQLAlchemy 2.1 documentation. Old text kept in a "Superseded by packet 004" note |
| Version line, purpose, document map, status legend | — | DEC-32 (2026-12-04): the version line gives the range DEC-15–DEC-32. The purpose, the 07 row and the status legend give the range DEC-01–DEC-32 or name DEC-32. Added the DEC-32 paragraph. Version unchanged. Old text kept in "Superseded by DEC-32" notes |
| Version line, purpose, document map, status legend | — | DEC-33 (2026-12-04): the version line gives the range DEC-15–DEC-33. The purpose, the 07 row and the status legend give the range DEC-01–DEC-33 or name DEC-33. The 07 row lists OI-01–OI-15. Added the DEC-33 paragraph. Version unchanged. Old text kept in "Superseded by DEC-33" notes |
| Version line, purpose, document map, status legend | — | DEC-34 (2026-12-05): the version line gives the range DEC-15–DEC-34. The purpose, the 07 row and the status legend give the range DEC-01–DEC-34 or name DEC-34. Added the DEC-34 paragraph. Version unchanged. Old text kept in "Superseded by DEC-34" notes |
| Version line, purpose, document map, status legend | — | DEC-35 (2026-12-05): the version line gives the range DEC-15–DEC-35. The purpose, the 07 row and the status legend give the range DEC-01–DEC-35 or name DEC-35. Added the DEC-35 paragraph. Version unchanged. Old text kept in "Superseded by DEC-35" notes |
| Version line, purpose, document map, status legend | — | DEC-36 (2026-12-05): the version line gives the range DEC-15–DEC-36. The purpose, the 07 row and the status legend give the range DEC-01–DEC-36 or name DEC-36. Added the DEC-36 paragraph. Version unchanged. Old text kept in "Superseded by DEC-36" notes |
| Version line, purpose, document map, status legend | — | DEC-37 (2026-12-06): the version line gives the range DEC-15–DEC-37. The purpose, the 07 row and the status legend give the range DEC-01–DEC-37 or name DEC-37. Added the DEC-37 paragraph. The DEC-31.4 bullet and the status legend record the scope-note confirmation (DEC-37.3). The glossary rows "Live update" and "Invalidation event" show the AC-29 parts as C. Version unchanged. Old text kept in "Superseded by DEC-37" notes |
| Version line, purpose, document map, status legend | — | DEC-38 (2026-12-06): the version line gives the range DEC-15–DEC-38. The purpose, the 07 row and the status legend give the range DEC-01–DEC-38 or name DEC-38. The 07 row lists OI-01–OI-16. Added the DEC-38 paragraph. Version unchanged. Old text kept in "Superseded by DEC-38" notes |
| Version line, purpose, document map, status legend | — | DEC-39 (2026-12-06): the version line gives the range DEC-15–DEC-39. The purpose, the 07 row and the status legend give the range DEC-01–DEC-39 or name DEC-39. Added the DEC-39 paragraph. Version unchanged. Old text kept in "Superseded by DEC-39" notes |
| Version line, purpose, document map, status legend | — | DEC-40 (2026-12-07): the version line gives the range DEC-15–DEC-40. The purpose, the 07 row and the status legend give the range DEC-01–DEC-40 or name DEC-40. Added the DEC-40 paragraph. Version unchanged. Old text kept in "Superseded by DEC-40" notes |
| Version line, purpose, document map, status legend | — | DEC-41 (2026-12-07): the version line gives the range DEC-15–DEC-41. The purpose, the 07 row and the status legend give the range DEC-01–DEC-41 or name DEC-41. Added the DEC-41 paragraph. Version unchanged. Old text kept in "Superseded by DEC-41" notes |
| Version line, purpose, document map, status legend | — | DEC-42 and DEC-43 (2026-12-07): the version line gives the range DEC-15–DEC-43. The purpose, the 07 row and the status legend give the range DEC-01–DEC-43 or name DEC-42 and DEC-43. Added the DEC-42 and DEC-43 paragraphs. Version unchanged. Old text kept in "Superseded by DEC-42 and DEC-43" notes |
| Version line, purpose, document map, status legend | — | DEC-44 (2026-12-08): the version line gives the range DEC-15–DEC-44. The purpose, the 07 row and the status legend give the range DEC-01–DEC-44 or name DEC-44. Added the DEC-44 paragraph. Version unchanged. Old text kept in "Superseded by DEC-44" notes |
| Version line, purpose, document map, status legend | — | DEC-45 (2026-12-08): the version line gives the range DEC-15–DEC-45. The purpose, the 07 row and the status legend give the range DEC-01–DEC-45 or name DEC-45. Added the DEC-45 paragraph. Version unchanged. Old text kept in "Superseded by DEC-45" notes |
| Version line, purpose, document map, status legend | — | DEC-46 (2026-12-09): the version line gives the range DEC-15–DEC-46. The purpose, the 07 row and the status legend give the range DEC-01–DEC-46 or name DEC-46. Added the DEC-46 paragraph. Version unchanged. Old text kept in "Superseded by DEC-46" notes |
| Version line, purpose, document map, status legend | — | DEC-47 (2026-12-11): the version line gives the range DEC-15–DEC-47. The purpose, the 07 row and the status legend give the range DEC-01–DEC-47 or name DEC-47. Added the DEC-47 paragraph. Version unchanged. Old text kept in "Superseded by DEC-47" notes |
| Version line, purpose, document map, status legend | — | DEC-62 (2026-12-29): the version line gives the range DEC-15–DEC-62. The purpose, the 07 row and the status legend give the range DEC-01–DEC-62 or name DEC-48–DEC-62. DEC-48–DEC-61 did not update these ranges. Added a note for DEC-48–DEC-61 and the DEC-62 paragraph. Version unchanged. Old text kept in "Superseded by DEC-62" notes |

### STE-based (advisory) language pass, 2026-12-02

This pass changes the form of the text only. It does not change scope, conditions, numbers, actors or exceptions. The result is STE-based (advisory). It is not STE-compliant.

- **Level and mode:** advisory level, `ste_check.py --mode descriptive`, with the shared technical-term list of the document set.
- **Checker counts (sections 1–8, without this section):** before the pass, 18 errors and 57 review findings. After the pass, 1 error and 37 review findings.
- **Kept TN/TV words:** the shared `--tn` list. The document also keeps these words as names or titles: "Finding and following work" (a section title in 01-work-management), "Board sorting", "Recurring items", "Outstanding task", "Finding disposition", "Meaning" (a table column), "reading order".
- **British spelling:** kept on purpose (organisation, behaviour, catalogue). The requester's organisation uses British English.
- **Accepted findings:**
  - The remaining error is `vs.` in the title of reference [1]. It is the title of an external source, so the pass does not change it.
  - Most remaining review findings are past participles that tell a state ("is deferred", "is kept", "is retained", "is required"). The others are "-ing" words in names and titles, and the short text of the change table. The pass keeps them.
  - The quoted example "see 03-access-control, AC-04" in section 3 is quoted text, so the pass does not change it. Other cross-references now use "refer to".
  - Three glossary entries keep an instruction ("Do not use …", "Do not confuse …"). These are usage instructions for the term.
- **Structural changes:** "See …" became "Refer to …". Semicolons became full stops. Three long cells in the document map now use `<br>` breaks. Two paragraphs in section 1 now have 6 sentences or fewer.

Changed C statements (the approver must check them):

| ID | Before | After |
|---|---|---|
| SC-08 (section 1) | (SC-08, C — see 01-work-management, SC-08) | (SC-08, C — refer to 01-work-management, SC-08) |
| Scope summary, portfolio reporting (DEC-28.2, DEC-29.2) | A larger request is refused, and a file is never partial (DEC-28.2, see 02-reporting, EX-02). … Export files are kept in the database for 60 minutes (DEC-29.2). | The service refuses a larger request, and a file is never partial (DEC-28.2, refer to 02-reporting, EX-02). … The database keeps export files for 60 minutes (DEC-29.2). |
| Scope summary, other bullets (DEC-16, DEC-17, DEC-19, DEC-22–DEC-24, DEC-26, SC-06) | See … / (see …) | Refer to … / (refer to …) |
| Status legend (DEC-15–DEC-29 are C) | (see 07-decision-register, OI-05) | (refer to 07-decision-register, OI-05) |
| Audience summary, Portfolio viewer (C) | Every assigned Okta user gets this role at first sign-in. | Every assigned Okta user receives this role at first sign-in. |
| Glossary, Active project · C | … equals Active; one of five confirmed labels. | … equals Active. Active is one of five confirmed labels. |
| Glossary, Assignee · C | A person assigned to a task; multiple assignees have equal responsibility. | A person assigned to a task. Multiple assignees have equal responsibility. |
| Glossary, Accountable project owner · C | The project's owner relationship, carrying the agreed owner-only actions; not an application-wide role. | The project's owner relationship, which carries the agreed owner-only actions. It is not an application-wide role. |
| Glossary, Current-position report · C | … at generation time, without reconstructing past portfolio/team states. | … at generation time. It does not reconstruct past portfolio/team states. |
| Glossary, Organisation field · C (DEC-16) | It can be used in portfolio filters, reports and exports. | Portfolio filters, reports and exports can use it. |
| Glossary, Board sort · C (DEC-24), detail P | Clearing it returns the manual order. | When a user clears it, the board returns to the manual order. |
| Glossary, Accepted risk · C (DEC-28.4) | … decided to accept instead of fixing it. | … decided to accept, not to fix. |

Modals and meanings that the approver must examine:

- Disclosure revision (P): "what a user may read" became "what a user can read". The pass reads "may" as permission.
- Three sentences now name an actor that the source did not name: "The service refuses a larger request" (scope summary), "When a user clears it" (board sort) and "The system keeps … The system never hard-deletes it" (retired field, P).
