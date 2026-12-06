# Reporting and Dashboards

| | |
|---|---|
| **Document** | 02-reporting.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.5 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service product owner |

## About this document

This document holds the reporting requirements for dashboards, metrics, report outputs, PDF and CSV exports and filters. It also holds the current-position data contract, the proposed dashboard layouts and the report field mappings. It also holds the new rules for custom fields in reporting (RCF-01–RCF-07) and the reporting rules for the manual RAG rating (DEC-22). It also holds the supported export maximum (EX-02, DEC-28) and the CSV formula-escaping policy (RP-09). (revised 2026-12-02, R-011, R-028, R-034)

Status markers use the legend in 00-overview: **C** confirmed, **P** proposed, **O** open.

Related documents:

- Permissions and viewer boundaries: 03-access-control (AC-01–AC-29). This document refers to AC IDs and does not restate them.
- Projects, tasks, publication, lifecycle, the RAG rating field and its rules (PR-02, PR-05) and custom field definitions (CF-01–CF-17): 01-work-management. The parent/child archive truth table (D-06), board sorting (KX-11) and real-time behaviour (RT-01–RT-07) are also in 01-work-management. (revised 2026-12-02, R-048)
- Workload, performance and recovery targets: 04-non-functional-and-operations.
- Report engine, export jobs and policy boundary (POL-01–POL-03, JOB-01–JOB-05): ARCHITECTURE.md.
- Acceptance tests for reporting: 06-delivery-and-acceptance (AT-42, AT-44–AT-53, the field-reporting tests in AT-54–AT-69, the RAG tests AT-93 and AT-94, and the new reporting tests within AT-120–AT-139). (revised 2026-12-02, R-011, R-028, R-029, R-034, R-049) The reporting access tests AT-43 and AT-91 are in 03-access-control.
- Decisions and open items: 07-decision-register.

---

## 1 Dashboard audiences and decisions

C: Provide the three dashboards and four reports. Use count cards, current-status bar charts, attention lists and sortable tables with accessible equivalents. Project access rules apply. P: The exact arrangement is proposed in section 8 (dashboard layouts). C (DEC-10, selected by DEC-31.1): The exact fields are in the report field mappings in sections 9–12. Their P parts are marked there. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Exact arrangement and fields are proposed in sections 8–12 of this document (dashboard layouts and report field mappings)."

| View | Decision supported | Output detail and access |
| :---- | :---- | :---- |
| Portfolio | Which projects need attention, and what is the overall position? | For all admitted roles: permitted projects by lifecycle status and priority, with dates, latest updates, risk/issue counts and the four task counts. Open a permitted project summary. Portfolio viewers receive no task or board links. The view shows the manual RAG rating with its reason and date (DEC-22). (revised 2026-12-02, DEC-22) |
| Project | What is the current position, what is blocked, and what must the owner address? | Project status, owner, dates, latest written update, risks/issues and task-state counts. The view shows the manual RAG rating with its reason and date (DEC-22). Contributors and administrators can open permitted tasks or the board. Project changes remain owner or administrator actions. (revised 2026-12-02, DEC-22) |
| Team | Which work waits, is underway, is blocked or is unassigned? | For contributors and administrators: the responsible team’s permitted project and operational tasks, four state counts, blocked items and unassigned outstanding tasks. Links open the matching authorised task list or board. |

Access for each view is defined in 03-access-control: AC-02 (Portfolio viewer reads), AC-03 and AC-04 (project visibility), AC-17 (operational task access) and AC-18 (team board/report entry).

### 1.1 Dashboard presentation

**DB-01  C.** Provide count cards, attention lists and sortable details.

DB-01.P  P. Place filters/refresh time above summaries. Charts, attention items and table use the proposed dashboard arrangement in section 8 (Proposed dashboard layouts).

**DB-02  C.** Use current project/task-state bar charts with accessible equivalents.

DB-02.P  P. Project rows show owner, status, priority, RAG rating, dates, update date, risks/issues and four task counts. (revised 2026-12-02, DEC-22)

**DB-03  C.** For open, unarchived projects, show the five independent indicators defined in M-02–M-05 (section 2). Display every applicable flag. The system never combines the flags into a calculated health rating or score. The system shows the flags separately from the manual RAG rating (DEC-22) and never combines them with it. (revised 2026-12-02, DEC-22)

> Superseded in part by DEC-22: “Display every applicable flag without combining them into an overall health rating or score.” The rule against a calculated rating or score still applies.

**DB-04  C.** Provide text/table equivalents with the same permitted chart information.

DB-04.P  P. Use keyboard controls, labelled statuses and responsive layouts with every field reachable.

### 1.2 Confirmed reporting scope

| Decision | Confirmed decision |
| :---- | :---- |
| DASH-01 Health | C: Use existing project information and the manual RAG rating (DEC-22). The system never calculates an overall health rating or score. (revised 2026-12-02, DEC-22) |
| DASH-02 History | C: Current position only. No historical comparisons or analytics capture. |
| DASH-03 Delivery | C: On-screen reports and PDF/CSV downloads on demand. No scheduled reporting. |
| DASH-04 Coverage | C: Portfolio, project and team dashboards. All four report types in section 3 (Report outputs and interaction). |
| DASH-05 PDF detail | C: Choose Summary or Detailed at PDF generation. Both options are included. |
| DASH-06 Filters | C: Standard filters. Export all matching permitted records. No saved personal views. |
| DASH-07 Lifecycle | C: Planned, Active, On Hold, Completed and Cancelled, maintained manually. |
| DASH-08 Attention | C: Past target, 30-day targets, blocked, no update and update older than 14 days. |
| DASH-09 Presentation | C: Count cards, current-state bars, attention lists and sortable detail tables. |

> DASH-01 superseded in part by DEC-22: “C: Existing project information; no overall health rating.”

DASH-06 and the complete-export rules (RP-02, EX-01, CR-02) apply within the supported export maximum in EX-02 (DEC-28). A request for more than the maximum is refused. It never produces a partial file. (added 2026-12-02, R-011, DEC-28)

DASH-01 and DASH-08 also apply to custom fields. Refer to RCF-05 and RCF-06 (section 7). The RAG rating is defined in 01-work-management (PR-02, PR-05). Who can set it is in 03-access-control (AC-10).

---

## 2 Metric definitions and counting rules

C: Attention flags apply to permitted, unarchived projects in Planned, Active or On Hold, after filters. Completed/Cancelled projects receive none of these flags. C (DEC-10, selected by DEC-31.1): Other reports default to unarchived projects/tasks. C (D-06, DEC-37.3): Archived-parent tasks are excluded. Archive scope obeys the parent/child archive truth table in 01-work-management, D-06. (revised 2026-12-02, R-048) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of these two sentences was "P". C (DEC-10): The risk status labels are Open, In Progress and Closed. P: The P parts of the metric rules that follow stay proposed. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Other reports default to unarchived projects/tasks, with archived-parent tasks excluded." and "Risk labels and remaining calculation details retain their proposed status."

| Metric | Confirmed rules and proposed calculation detail |
| :---- | :---- |
| M-01 Projects by status | C: Use Planned, Active, On Hold, Completed and Cancelled. Open means the first three states. C (DEC-10, DB-05, `status` and `archived` field mappings): Count distinct project IDs by current manual status. An unarchived project is not necessarily Active. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". |
| M-02 Past target | C: Flag an eligible project whose target date is before today. A target of today is not past target. Missing targets satisfy neither date flag. Show “No target recorded” as missing data, not a sixth attention flag. |
| M-03 Upcoming targets | C: Flag an eligible project with a target from today inclusive through today + 29 calendar days: [today, today + 30 days). Display the actual window. The 30-day horizon is confirmed. |
| M-04 Blocked work | C: Flag an eligible project with at least one Blocked task. Count the project once, even when several tasks are blocked. C (DEC-10, `blocked_count` field mapping): Count distinct eligible task IDs for task-level blocked totals. C (D-06, DEC-37.3): Exclude archived tasks from these totals (D-06). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of this sentence was "P". P: An individually archived Blocked task never flags an open project. This applies under every archive scope, also under Include archived. The archive scope (D-06) decides which task rows and counts appear. It does not change the flag. (revised 2026-12-02, N-016, DEC-29) (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Exclude archived tasks and count distinct eligible task IDs for task-level blocked totals." |
| M-05 Update freshness | C: Separate No written update from Update older than 14 days. Task/grant edits do not refresh it. C (DEC-10, PUB-02 by DEC-02): Use latest non-withdrawn `progress_published_at`. Corrections preserve it. Stale means timestamp < now minus 14 × 24 hours. Exactly 14 days is not older. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the last four sentences was "P". |
| M-06 Risks and issues | C (DEC-10, PUB-01–PUB-03 by DEC-02): Count separate published Risk and Issue records in Open/In Progress. Exclude Closed and withdrawn records. Severity/scores are outside the selected fields. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Proposed vocabulary and publication rules need approval." |
| M-07 Tasks by state | C (DEC-10, task count field mappings): Count each eligible task once in its confirmed workflow state. Outstanding means To Do/In Progress/Blocked. Done/total are counts, not project completion. P: A future ratio is N/A when no tasks exist. C: Four workflow labels and manual project lifecycle remain agreed. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Count each eligible task once in its confirmed workflow state. Outstanding means To Do/In Progress/Blocked. Done/total are counts, not project completion." |
| M-08 Team work | C (DEC-10, `work_origin` and `unassigned_outstanding` field mappings): Split eligible work into project/operational origin. Unassigned outstanding means zero stored assignees and not Done. P: `needs_active_assignee` is separate (refer to 01-work-management, ON-03). C (DEC-10, section 12.1): Counts do not imply capacity. C: Task/team detail is unavailable to Viewers. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Split eligible work into project/operational origin. Unassigned outstanding means zero stored assignees and not Done." and "Counts do not imply capacity." |
| M-09 Projects by RAG | C (DEC-31.4): Count distinct permitted projects by current RAG rating: Red, Amber, Green and Not rated. This count is separate from the attention indicators (M-02–M-05). The RAG counts and the attention flag counts must not be combined. (added 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". |

Publication and withdrawal rules for progress updates and risks/issues are in 01-work-management (PUB-01–PUB-03).

### 2.1 Filters and totals

**DB-05  C / P. C:** Provide standard filters relevant to each report: project owner, lifecycle status, priority, RAG rating (Red, Amber, Green, Not rated) and target-date range. Team reporting also supports team, project, task state and project/operational work. C (DEC-10, selected by DEC-31.1): The exact field mapping (sections 9–12) and the filter defaults are decided. Count distinct records. Multiple assignees, board appearances and teams must not multiply task or portfolio totals. C (D-06, DEC-37.3): The archive controls apply 01-work-management, D-06. (revised 2026-12-02, DEC-22) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The archive controls stay proposed. They apply 01-work-management, D-06." (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Archive controls, exact field mapping and filter defaults remain proposals. Count distinct records. Multiple assignees, board appearances and teams must not multiply task or portfolio totals."

> Superseded in part by DEC-22: “project owner, lifecycle status, priority and target-date range”. DEC-22 adds the RAG rating filter.

RCF-01 adds custom-field filters to this standard set (section 7).

**DB-06  P.** If a portfolio team filter is added, define it as projects with an eligible task owned by that team. Display whole-project task totals and label that scope. Team dashboards show only the selected team’s contribution. Team-group project counts overlap and must not be summed into a portfolio total. Only contributors and administrators can use this filter. Portfolio viewers are never offered it, and the server refuses a viewer request that carries it. The filter shows which teams work in a project (refer to 03-access-control, AC-02, D-03.P). (revised 2026-12-02, R-031)

C (DEC-10, selected by DEC-31.1): Use Europe/London as the reporting timezone for date boundaries. Update age uses elapsed time. The support calendar does not pause it. C: Flags can possibly overlap. Thus, their counts must not be summed as distinct projects. Date filters do not reconstruct earlier states. Reporting remains current position only. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the first three sentences was "P".

---

## 3 Report outputs and interaction

C: Include all four report types that follow, using current information, standard filters and on-demand PDF/CSV downloads. C (DEC-10, selected by DEC-31.1): The exact fields are in the report field mappings in sections 9–12. Their P parts are marked there. P: The layout is proposed, except the PDF content choices in PDF-01 (section 4). Each output must identify generation time, filters and permitted scope. C (DEC-10, FL-01): Date filters select current records. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Exact fields and layout remain proposals except the PDF content choices in PDF-01 (section 4). Each output must identify generation time, filters and permitted scope. Date filters select current records." and the column heading "Purpose and proposed field detail".

| Confirmed report | Purpose and field detail |
| :---- | :---- |
| Portfolio status | One row per permitted project: owner, lifecycle status, priority, target date, latest update date, task-state counts and separate unresolved risk/issue counts. It also shows the manual RAG rating with its reason (DEC-22). Suitable for portfolio review and spreadsheet analysis. The system shows no calculated health rating or score. (revised 2026-12-02, DEC-22) |
| Project summary | One project’s purpose, owner, dates, lifecycle status, latest written update, task-state counts and unresolved risks/issues. This report supports either PDF detail option. Its name does not limit it to the Summary option. It shows the manual RAG rating with its reason and date (DEC-22). The system shows no calculated health rating or score. (revised 2026-12-02, DEC-22) |
| Risks and issues | Permitted records grouped by project and kind, with title, responsible person, status and action notes. Provide filters for kind/status/project/owner. Severity-based sorting requires a later data-field decision. |
| Team work | For contributors and administrators: task counts by state and origin, plus permitted blocked and unassigned work. Include team, project/operational origin, task title/state and assignees only where the recipient can read tasks. |

> Portfolio status and Project summary superseded in part by DEC-22: “no overall health rating” and “No overall health rating.” (Note moved below the complete table: revised 2026-12-02, R-052.)

### 3.1 Formats and export behaviour

**RP-01  C.** Provide standard filters, sortable dashboard detail tables and exports of every matching permitted record across pages. C (DEC-10, sections 9.1, 10, 11.2 and 12.1): Other report tables also support sorting, consistent totals and authorised drill-through. C (AC-02): Viewers can open project summaries, updates and risks/issues. Tasks, boards and discussions remain inaccessible (refer to 03-access-control, AC-02). (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "C / P", and the P part had the marker "P".

C: Sorting by custom fields applies only to boards (DEC-24, refer to 01-work-management, KX-11 and CF-15). Report tables and dashboard tables keep their sort rules in DB-01 and RP-01. They do not offer custom-field sorting. (added 2026-12-02, DEC-24)

**RP-02  C / P. C:** Provide on-demand PDF reports with a Summary or Detailed choice and CSV downloads for analysis. Both PDF options and CSV include the full matching permitted population. C (DEC-10, section 9.2): Preserve Unicode/dates. C (RP-09, DEC-37.3): Protect CSVs from formula execution. P: Use readable PDF columns, repeated headings and page numbers. C: PDF-01 (section 4) defines content options. C (DEC-37.3): RP-09 defines the CSV formula-escaping policy. C (DEC-28.2): EX-02 defines the supported maximum for each report and mode. (revised 2026-12-02, R-011, R-034) (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Preserve Unicode/dates and protect CSVs from formula execution." and the marker "P" of "PDF-01 (section 4) defines content options." and "EX-02 defines the supported maximum for each report and mode." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "Protect CSVs from formula execution." and of "RP-09 defines the CSV formula-escaping policy." was "P".

**RP-03  C.** Apply current scope at generation/publication/download (JOB-03, JOB-04, DEC-08). JOB-01–JOB-05 (refer to ARCHITECTURE.md, DEC-08) define asynchronous generation, short-lived private output and invalidation, with no permanent report archive. Viewer exports retain only permitted project/update/risk/aggregate fields (AC-02, section 9.2). Report-specific maximum values obey EX-02 (DEC-28). All-matching scope remains confirmed for every request within the maximum. (revised 2026-12-02, R-011, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Apply current scope at generation/publication/download. JOB-01–JOB-05 (refer to ARCHITECTURE.md) propose asynchronous generation, short-lived private output and invalidation, with no permanent report archive. Viewer exports retain only permitted project/update/risk/aggregate fields."

**RP-04  C.** Reporting is user initiated. Scheduled report generation and delivery are outside the first reporting release. Recipient lists, delivery schedules and automated distribution are not release requirements.

**RP-09  C / P. CSV formula-escaping policy.** C (DEC-37.3): Every CSV uses one escaping policy. It protects spreadsheet users and keeps each original value recoverable. (added 2026-12-02, R-034) RP-09 is a scope-note ID of DEC-31.4. DEC-37.3 confirms the scope note, so every part of RP-09 is C, except one. The list of supported spreadsheet clients stays P, because no value is recorded yet. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the first sentence had the marker "P", and the text said "Its P parts stay P until the approver confirms the DEC-31.4 scope. Only the C sentence in the first bullet is C."

- C (DEC-37.3): Typed columns are written in their fixed format without escaping. Typed columns are IDs, display IDs, counts, booleans, dates, timestamps, the `rag` value and number custom fields. C (RCF-03, section 9.2, CF-11, DEC-10, DEC-31.5): Canonical IDs, counts, booleans, dates, timestamps and number custom fields keep their fixed CSV formats with no added apostrophe. This includes negative numbers. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of this bullet was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first two sentences was "P".
- C (DEC-37.3): All other columns are text columns. Examples are titles, names, descriptions, update text, RAG reasons, action notes, option labels, text, long text and URL values, `filters_json` and JSON array cells. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): If a text cell starts with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return, the writer adds one leading apostrophe (`'`). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The rule checks only the first character of the whole cell. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): Every cell is enclosed in double quotes. A double quote inside a value is doubled. Line breaks stay inside the quoted cell. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): Files use UTF-8 encoding. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): To recover the original value, a consumer removes one leading apostrophe from a text cell that starts with one. Every such cell was escaped, so the rule is unambiguous. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The export dialog help text states this recovery rule. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): Escaping is not truncation. Apart from the added apostrophe, a text cell keeps the full original text. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): Screen and PDF outputs show the original value without the apostrophe. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- P: The supported spreadsheet clients are not recorded yet. Tests use those clients. C (DEC-37.3): Tests use a reference CSV parser on every text column (refer to 06-delivery-and-acceptance). (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The supported spreadsheet clients are not recorded yet. Tests use those clients and a reference CSV parser on every text column (refer to 06-delivery-and-acceptance)."

### 3.2 Refresh and empty states

**RP-05  C / P.** C (DEC-28.7, RT-06, DEC-31.4): Refresh when the user opens a report or selects Refresh. P: Also refresh when the user changes a filter. Show generation time and clear loading/error states. A failed refresh must not label old data as current. Distinguish zero results, missing data and permission denial. C (DEC-17, RT-06, DEC-31.4): Dashboards and reports do not update live and do not poll automatically. The user decides when to refresh. C (DEC-28.7): The first release shows no “new changes” notice (RP-08 is withdrawn by DEC-28). C: Saved personal filter views are outside this release. (revised 2026-12-02, DEC-17) (revised 2026-12-02, R-016, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P / C", and the P part said "Refresh when the user opens a report, changes a filter or selects Refresh." and "Dashboards and reports do not update live and do not poll automatically. The user decides when to refresh. The first release shows no “new changes” notice (RP-08 is withdrawn by DEC-28)."

> Superseded by DEC-17 (through RT-06): “Automatic polling remains proposed.”

> Superseded by DEC-28: “They follow 01-work-management, RT-06: the screen can show “New changes available — Refresh”, and the user decides when to refresh.”

**RP-08  Withdrawn.** C: RP-08 is withdrawn by DEC-28. The first release has no dashboard or report “new changes” notice. Dashboards and reports refresh on load and when the user selects Refresh (RP-05). The ID is kept and is not reused. (added 2026-12-02, DEC-17) (revised 2026-12-02, R-016, DEC-28)

> Withdrawn text: “The “New changes available” notice must not disclose anything the user cannot read. The server sends it only for changes inside the user’s current authorised report scope, under 03-access-control, AC-27. The notice carries no record names, values or counts.”

---

## 4 PDF content and export rules

**PDF-01  C.** At PDF generation, offer Summary and Detailed. Both use the same report scope and filters, including every permitted matching record. The unresolved lists in the table that follows apply to project-summary sections. The separate Risks and Issues report includes all records selected by its filters, including closed records if selected.

| PDF option | Confirmed content |
| :---- | :---- |
| Summary | Project sections: key fields, dates, task counts, a labelled latest-update extract with its date, and a compact unresolved risk/issue list. Risks and Issues report: concise entries for every matching record, under its selected filters. |
| Detailed | Applicable summary fields plus the full latest update and its date, and full descriptions/action notes for the included risks/issues. Project-summary sections include unresolved risks/issues. The separate register uses its filters. Text can continue onto additional pages. |

RCF-04 (section 7) defines which custom fields each PDF option shows.

C (DEC-22, DEC-27): Both PDF options show the RAG rating and its reason in each project section. The field mapping is in sections 9.1 and 10.1. (added 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

### 4.1 Content and layout rules

**PDF-02  C / P. C:** The PDF detail choice changes presentation, not record scope or permissions. It does not request earlier updates or task discussion. Detailed text must not be silently truncated. C (DEC-10, section 12.1): Keep project narratives in project sections rather than repeating them for every team task. C (DEC-10): Sections 9–12 give the report-specific PDF content and CSV columns. Their P parts are marked there. P: The report-specific PDF layouts remain proposals. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Keep project narratives in project sections rather than repeating them for every team task. Report-specific PDF layouts and CSV columns remain proposals."

**PDF-03  C.** For Summary, use a literal extract of up to 500 Unicode characters (DEC-10). Shorten it to a word boundary when needed and label it as an extract. Add an ellipsis only if text is omitted. Use the saved wording rather than an automatically written paraphrase. Show “No update recorded” when absent. Do not invent an update. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "For Summary, propose a literal extract of up to 500 Unicode characters, shortened to a word boundary when needed and labelled as an extract." and "Exact extract length remains proposed."

### 4.2 Filter behaviour

**FL-01  C / P. C:** The standard filter set is confirmed in DB-05. It includes the RAG rating filter (DEC-22). C (DEC-10, selected by DEC-31.1): Apply relevant filters consistently to the report table, counts and exports. Combine different filter fields with AND. Where multiple values in one field are supported, use OR. Use inclusive target-date bounds, reject a reversed range and exclude undated targets only while a target-date filter is active. Missing targets remain visible without that filter. C (DB-05, DEC-22): The RAG filter offers Red, Amber, Green and Not rated. Several selected values combine with OR. (revised 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the filter rules and of the RAG filter sentences was "P", and the text said "Propose inclusive target-date bounds".

C (DEC-10, selected by DEC-31.1): Default to unarchived records, show applied filters, provide Clear filters and distinguish a filtered empty result from denied access. A report date range selects present records by their recorded dates. C: Do not provide saved personal views in this release. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the first two sentences was "P".

C (D-06, DEC-37.3): Archive scope obeys 01-work-management, D-06. This applies to report tables, counts, attention flags, CSV rows and PDF entries. C (DEC-10, `archived` field mapping): The archive mode is a separate choice from the lifecycle status filter. C (DEC-10, section 9.2): `filters_json` records the selected archive mode. P: The CR-01 metadata also records it. (added 2026-12-02, R-048) P: Attention flags use only unarchived tasks, under every archive scope (M-04). (revised 2026-12-02, N-016, DEC-29) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "`filters_json` and the CR-01 metadata record the selected archive mode." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first two sentences was "P".

Custom-field filters (RCF-01) obey the same FL-01 rules.

### 4.3 Complete exports

**EX-01  C / P. C:** PDFs and CSVs include all permitted records matching the selected report and filters, independent of screen page and page size. Summary must not become a first-page or top-items export. C (DEC-10, field mappings): Retain one row or entry per report entity. P: Show totals and generation time. C (DEC-28.2): EX-02 defines the supported maximum and the refusal of larger requests. (revised 2026-12-02, R-011, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Retain one row or entry per report entity." and "EX-02 defines the supported maximum and the refusal of larger requests."

**EX-02  C / P. Supported export maximum.** C: Each report and mode has a supported maximum, agreed from load tests. A request for more than the maximum is refused with a clear message that suggests narrower filters. There is never a partial file (DEC-28). C (DEC-37.3): The detail rules that follow are C, except the parts marked P. EX-02 is a scope-note ID of DEC-31.4, and DEC-37.3 confirms the scope note. P: The maximum values stay P until the Increment 6 load tests record them. (added 2026-12-02, R-011, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: The detail rules that follow are proposals for review." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The detail rules that follow are proposals for review, except the parts marked C. EX-02 is a scope-note ID of DEC-31.4. Its P parts stay P until the approver confirms the DEC-31.4 scope."

- C (DEC-28.2, DASH-05): A mode is one output: Summary PDF, Detailed PDF or CSV. Each report has its own maximum for each mode. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-37.3): Each maximum is a number of matching permitted rows or entries: projects, risks/issues or tasks. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The Portfolio status and Project summary PDFs embed the unresolved risks/issues of each project (PDF-01). For these PDFs, the maximum also limits the total number of embedded risk/issue entries. The server counts the projects and the embedded entries before generation. If either count is more than its limit, it refuses the request. (revised 2026-12-02, R-011, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The tested envelope includes the embedded risk/issue entries, with maximum-length descriptions and action notes in Detailed. (revised 2026-12-02, R-011, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- P: The maximum values are not recorded yet. C (DEC-28.2, FIX-02 by DEC-14): The load tests that set them are in 06-delivery-and-acceptance. They use maximum-width rows, maximum-length text and skewed data. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of the last two sentences was "P".
- C (DEC-28.2, JOB-02 by DEC-08): The server counts the matching permitted records before generation starts. If the count is more than the maximum, it refuses the request. It creates no job and no file. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-28.2): The refusal message suggests narrower filters. C (DEC-37.3): It names the report and mode and states the supported maximum. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "The refusal message names the report and mode, states the supported maximum and suggests narrower filters." with the marker "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "It names the report and mode and states the supported maximum." was "P".
- C (DEC-28.2): A request that is equal to or less than the maximum must produce the complete file. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-28.2, JOB-02 by DEC-08): If generation still fails, the job ends with an error message and no file. A failed job is never shown as a complete file. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-28.2, EX-01): The maximum never truncates or samples the population. Summary must not become a first-page or top-items export (EX-01). (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-37.3): On-screen reports and dashboards are paged. The export maximum does not apply to them. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

P: The table that follows holds the maximum values. Each value is to record from the load tests. (revised 2026-12-03, DEC-31)

| Report | Summary PDF | Detailed PDF | CSV |
| :---- | :---- | :---- | :---- |
| Portfolio status | To record | To record | To record |
| Project summary | To record | To record | To record |
| Risks and issues | To record | To record | To record |
| Team work | To record | To record | To record |

---

## 5 Current position reporting and data

C: Report the current saved position. The first reporting release does not reconstruct prior states, compare reporting periods or provide team flow trends. It does not require analytics event capture, persisted project snapshots or snapshot schedules. Existing business records and their retention rules remain applicable.

| Current data source | First reporting release |
| :---- | :---- |
| Projects and tasks | Read current project fields and task states under the selected scope. Dates support present-day flags and current-record filters. Current Done counts do not describe how many tasks finished during an earlier week or month. |
| Updates and discussion | Preserve comments and metadata. PUB-01–PUB-03 (refer to 01-work-management, DEC-02) define controlled progress revisions and withdrawal. Current summaries read the latest non-withdrawn publication time/text. Record audit is separate from historical analytics. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "PUB-01–PUB-03 (refer to 01-work-management) propose controlled progress revisions and withdrawal." |
| Archived records | An archived view reads the current retained project/task records. It does not reconstruct their values at the archive date. Current permissions apply to archived records and exports. C (D-06, DEC-37.3): The parent/child archive rules (01-work-management, D-06) decide which records it reads. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "An archived view reads the current retained project/task records under the proposed archive rules." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P". |

Custom field values are current values too. Reports read the value stored now. They do not reconstruct earlier values from task activity (ACT-01, CF-12).

Real-time events (RT-01–RT-07) are not analytics capture under DASH-02. Reports do not read the event stream.

### 5.1 Current report data contract

**CR-01  C / P.** C (POL-03, DEC-07): Use a consistent current-data read for related cards, rows and totals. P: Include generated-at time, reporting timezone, metric/calculation version, filters, archive mode and the authorised scope. Distinguish the data state used by the report from later changes made by another user. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

**CR-02  C.** Export all matching permitted records across pages. C (POL-01, DEC-07): Apply permissions before aggregation/export. C (DEC-10, field mappings): Retain one project per portfolio row, one risk/issue per register row and one task per permitted team-detail row. List multiple assignees within a task row without duplicating task totals. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "C / P", and the P part had the marker "P".

**CR-03  C.** A download records current results at generation time and labels that time (DEC-10, section 9.2). Later values can possibly be different. JOB-03/JOB-04 (refer to ARCHITECTURE.md, DEC-08) define a private 60-minute handoff with disclosure revalidation. This is not historical reporting. Each user has at most one queued or running export, and at most 20 export jobs are queued overall (JOB-02, DEC-08). The supported export maximum obeys EX-02 (DEC-28). (revised 2026-12-02, R-011, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "A download records current results at generation time and labels that time." and "JOB-03/JOB-04 (refer to ARCHITECTURE.md) propose a private 60-minute handoff with disclosure revalidation." and "Exact per-user quotas remain open pending measured engineering approval."

### 5.2 Reporting features outside this release

C: The current-position decision defers the former conditional history proposals RH-01–RH-03. Preserve comments, author/time metadata, existing records and the written-update history (PUB-01–PUB-03, DEC-02). The following analytics are not first-release outputs. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "and the proposed written-update history."

| Deferred output | Boundary for this release |
| :---- | :---- |
| Period comparisons | No project snapshots, previous-period changes or reconstructed historical portfolio/team states. |
| Completion and flow trends | No completed-per-period, cycle-time, lead-time or time-in-progress charts. Current counts by workflow state remain available. |
| Blocked duration | No elapsed or cumulative blocked-time report. Current Blocked counts and permitted blocked-item lists remain available. |
| Historical delivery | No historical on-time-delivery rate. Current targets and the confirmed past-target flag remain available. |

---

## 6 Reporting implementation

**RP-06  C / P.** P: Implement one current-reporting layer, reused by dashboards and PDF/CSV generation. C (DEC-15): The layer is in the Python service layer of the FastAPI application and uses PostgreSQL. C (POL-01, DEC-07): Apply role/project filters before aggregation. P: Return report/metric IDs, calculation version, generation time, filters, archive mode and results. C (DASH-02): No analytics snapshot subsystem is required for this scope. C (DEC-19): Dashboards and reports use the same documented, versioned internal JSON API as the rest of the web UI (DEC-19). External access to that API by other programs is deferred until after the first release. (revised 2026-12-02, DEC-15, DEC-19) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Implement one current-reporting layer in the Python service layer of the FastAPI application and PostgreSQL, reused by dashboards and PDF/CSV generation."

> Superseded by DEC-15 and DEC-19: “Implement one current-reporting layer in Django and PostgreSQL … No analytics snapshot subsystem or separate public API is required for this scope.”

**RP-07  C / P.** C (POL-03, DEC-07): Use the same current-data state for cards/tables or refresh together. P: Pagination never changes totals. C (POL-03, DEC-07): POL-03 (refer to ARCHITECTURE.md) decides that there is no application report-result cache initially. C (POL-03, DEC-07, DEC-11): Measure indexed PostgreSQL at the representative workload in 04-non-functional-and-operations (Operating targets and recovery), including parallel export work. C (POL-03, DEC-07): Introduce caching only after evidence and a reviewed invalidation design. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "POL-03 (refer to ARCHITECTURE.md) proposes no application report-result cache initially."

### 6.1 Verification

The reporting acceptance scenarios from specification v1.11 §25 and §26 are now in other documents. This document does not repeat them.

| Test IDs | Document | Subject |
| :---- | :---- | :---- |
| AT-42, AT-44–AT-50 | 06-delivery-and-acceptance | Distinct counting, filters and complete exports, date and update rules, archives, no calculated health rating (AT-47, revised for DEC-22), current position, PDF options, report coverage |
| AT-51–AT-53 | 06-delivery-and-acceptance | Lifecycle labels, attention boundaries, presentation |
| AT-43 | 03-access-control | Portfolio viewer reporting boundary |
| Field-reporting tests within AT-54–AT-69 | 06-delivery-and-acceptance | RCF-01–RCF-06 |
| AT-94 | 06-delivery-and-acceptance | RAG rating in filters, dashboards, CSV columns and both PDFs (M-09, DEC-22) |
| AT-91 | 03-access-control | Who can set the RAG rating, and viewer read access to it (DEC-22) |
| New reporting tests within AT-120–AT-139 | 06-delivery-and-acceptance | EX-02, RP-09, RCF-07, explicit one-project scope (RCF-03, RCF-04), `task_display_id`, archive scope (D-06). (added 2026-12-02, R-011, R-028, R-029, R-034, R-048, R-049) |

---

## 7 Custom fields in reporting

C: DEC-16 provides organisation fields and project custom fields. Organisation fields are usable in portfolio filters, reports and exports. Definitions, types, limits and retirement are in 01-work-management (CF-01–CF-14). Viewer access to custom field values is in 03-access-control (AC-23–AC-26, implementing CF-07).

Status: RCF-02 and RCF-04–RCF-06 are C (DEC-31.4). RCF-01, RCF-03 and RCF-07 are C (DEC-31.4, DEC-37.3). DEC-31.4 closed open item OI-05. Two parts of RCF-01 and RCF-03 waited for a scope-note ID. DEC-37.3 confirms the scope note, so these parts are C: (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "RCF-01, RCF-03 and RCF-07 are C / P." and "Two parts of RCF-01 and RCF-03 wait for a scope-note ID. They stay P until the approver confirms the DEC-31.4 scope:"

* the filter-matrix cells in RCF-01 that only RCF-07 decides (RCF-07)
* the formula protection in RCF-03 (RP-09).

RCF-07 is a scope-note ID. C (DEC-37.3): Every cell of RCF-07 is C. The status list after its tables names the source of each cell. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The status list after its tables marks the cells that RCF-01, RCF-02 or FL-01 decide. These cells are C." Superseded by DEC-31: "P: These rules are proposals for review (open item OI-05 in 07-decision-register)."

**RCF-01  C / P. Filters.** Organisation fields on projects and organisation risk/issue fields of filterable types are added to the standard report filters (DB-05, FL-01). Organisation task fields are added to the team report filters. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

- Filterable types are the types listed in 01-work-management, CF-13: single-select, multi-select, person, checkbox, date (range) and number (range).
- Custom-field filters obey FL-01. Different fields combine with AND. Several selected values in one field combine with OR.
- A date or number range filter excludes records with no value only while that filter is active.
- Retired fields are not offered as filters (CF-09).
- `filters_json` records each custom-field filter by its stable field key (CF-04).
- A Portfolio viewer is never offered a task field or a field marked “Contributors only” as a filter (refer to 03-access-control, AC-23–AC-26).
- C (DEC-37.3): RCF-07 defines which fields each report offers as filters, by record type and field type. This part covers the filter-matrix cells that only RCF-07 decides. (added 2026-12-02, R-028) (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

**RCF-02  C. Grouping.** Users can group the portfolio dashboard and the portfolio status report by one organisation single-select field on projects (for example business area). Group counts are distinct project counts. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

- Projects with no value for the field appear in a group labelled “No value”.
- Grouping does not change the report population, the totals or the attention flags.
- Grouping is chosen for the current view only. It is not saved as a personal view (DASH-06).

**RCF-03  C / P. CSV.** After the standard keys, add one CSV column per active organisation field of the report’s record type. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

- The CSV column key is `cf_<key>`, where `<key>` is the stable field key (CF-04).
- The CSV columns are in the field display order.
- Values are written as follows:

| Field type | CSV value |
| :---- | :---- |
| Single-select | The option label |
| Multi-select | A JSON array of option labels |
| Person | A JSON array of `{user_id, name}` objects, like `assignees_json` |
| Checkbox | `true` or `false` |
| Date | `YYYY-MM-DD` |
| Number | The number as plain digits |
| Text, long text, URL | The full text |
| Any type, no value | Blank |

- Project custom fields appear only with an explicit one-project scope. The request must have a project filter that selects exactly one project. The user must have read access to that project. (revised 2026-12-02, R-029)
- The server chooses the columns from the request scope before it reads any results.
- A result that happens to contain records of one project does not add project custom fields.
- With an explicit one-project scope, an empty result has the same headers as a non-empty result.
- Without that scope, no project custom field key, label or value appears in headers or PDF labels.
- Retired fields are excluded.
- The common CSV conventions (section 9.2) apply to these values, including Unicode preservation and quoting. C (RP-09, DEC-37.3): Formula protection obeys RP-09. (revised 2026-12-02, R-034) (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P".
- Viewer CSVs leave out fields marked “Contributors only” (refer to 03-access-control, AC-23–AC-26).

**RCF-04  C. PDF.** The PDF options show custom fields as follows. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

- Summary shows the organisation fields that an administrator marks “show in summary”.
- Detailed shows all active organisation fields of the record type.
- Detailed also shows project custom fields only under an explicit one-project scope, as defined in RCF-03. (revised 2026-12-02, R-029)
- Retired fields are excluded. Viewer PDFs leave out fields marked “Contributors only” (refer to 03-access-control, AC-23–AC-26).
- Long text values obey PDF-02. Detailed must not silently truncate them.
- A field appears only in a PDF section of its own record type. Fields on projects appear in project sections. Risk/issue fields appear in risk/issue entries. Task fields appear in task entries. (revised 2026-12-02, N-020, DEC-29)
- PDF display depends on the PDF mode, the "show in summary" flag, the record type and the authorised one-project scope. Filter eligibility (RCF-07) never decides whether a field appears in a PDF. (revised 2026-12-02, N-020, DEC-29)

**RCF-05  C. No custom attention flags.** Custom fields never create attention flags. The five confirmed indicators (DASH-08, M-02–M-05) stay the only flags. A custom date field is not a target date. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

**RCF-06  C. Administrator-defined status fields.** The built-in manual RAG rating (DEC-22) is the official rating. Administrators can still create other select fields. The system reports them like any other field. It does not calculate, combine or highlight them. (added 2026-12-02, DEC-16) (revised 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

> Superseded by DEC-22: “DASH-01 says there is no overall health rating. An administrator can still create a field such as “RAG status”. The system does not calculate, combine or highlight it. It is reported like any other field. This rule needs explicit confirmation (see 07-decision-register, OI-02).” OI-02 is closed by DEC-22.

**RCF-07  C. Report × field-type filter matrix.** C (DEC-37.3): This matrix defines which custom fields each report offers as filters. (added 2026-12-02, R-028) RCF-07 is a scope-note ID of DEC-31.4. DEC-37.3 confirms the scope note, so every cell is C. The status list after the tables names the source of each cell. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P", the first sentence had the marker "P", and the text said "Its P parts stay P until the approver confirms the DEC-31.4 scope. The status list after the tables marks the C cells."

| Report or dashboard | Organisation fields on projects | Organisation risk/issue fields | Organisation task fields | Project custom fields |
| :---- | :---- | :---- | :---- | :---- |
| Portfolio dashboard, Portfolio status report | Filter | No | No | No |
| Project dashboard | No | No | No | No |
| Project summary report | Filter, combined with the selected project (section 10.2) | No | No | No |
| Risks and issues report | Filter on the parent project (section 11.1) | Filter | No | No |
| Team dashboard, Team work report | No | No | Filter | No |

| Field type | Filter form | Grouping (RCF-02) |
| :---- | :---- | :---- |
| Single-select | One or more options. Several options combine with OR | Yes, for organisation fields on projects, on the portfolio dashboard and portfolio status report |
| Multi-select | One or more options. A record matches if it has any selected option | No |
| Person | One or more people. A record matches if it has any selected person | No |
| Checkbox | True or false | No |
| Date | Inclusive date range | No |
| Number | Inclusive number range | No |
| Text, long text, URL | Not filterable. Output obeys RCF-03 and RCF-04 (revised 2026-12-02, N-020, DEC-29) | No |

Status of the cells (revised 2026-12-03, DEC-31):

* C (RCF-01, DB-05, DEC-31.4): the "Filter" cell for organisation fields on projects in the Portfolio dashboard and Portfolio status report row. Superseded by DEC-31: this cell had the marker "P".
* C (RCF-01, DB-05, DEC-31.4): the "Filter" cell for organisation risk/issue fields in the Risks and issues report row. Superseded by DEC-31: this cell had the marker "P".
* C (RCF-01, DB-05, DEC-31.4): the "Filter" cell for organisation task fields in the Team dashboard and Team work report row. Superseded by DEC-31: this cell had the marker "P".
* C (RCF-01, DEC-16, DEC-31.4): every cell of the Project custom fields column. Superseded by DEC-31: these cells had the marker "P".
* C (RCF-01, FL-01, DEC-10, DEC-31.4): the filter form cells of these rows: single-select, multi-select, person, checkbox, date, and text, long text and URL (CF-13). In the Number row, the number range is C. Superseded by DEC-31: these cells had the marker "P".
* C (RCF-02, DEC-31.4): every cell of the Grouping column. Superseded by DEC-31: these cells had the marker "P".
* C (RCF-07, DEC-37.3): these cells. Only RCF-07 decides them. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: these cells. Only RCF-07 decides them. They stay P until the approver confirms the DEC-31.4 scope:"
  * the Project dashboard row and the Project summary report row, for organisation fields
  * the "No" cells for organisation risk/issue fields and organisation task fields in the Portfolio dashboard and Portfolio status report row
  * the parent-project "Filter" cell and the organisation task fields cell in the Risks and issues report row
  * the organisation fields on projects cell and the organisation risk/issue fields cell in the Team dashboard and Team work report row
  * the word "Inclusive" in the Number row. Only RCF-07 states that a number range is inclusive.

- C (RCF-01, DEC-16, DEC-31.4): Project custom fields are never report filters. Their board filters are in 01-work-management, CF-13. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (CF-14, RCF-01, DEC-31.4): A promoted field (01-work-management, CF-14) is an organisation field. It obeys the C cells of this matrix by its record type and field type. C (RCF-07, DEC-37.3): It obeys the other cells in the same way. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "It obeys this matrix by its record type and field type." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: It obeys the P cells in the same way."
- C (CF-13, CF-14, RCF-03, RCF-04, DEC-31.4): A promoted text, long text or URL field is not filterable. Its output obeys RCF-03 and RCF-04. (revised 2026-12-02, N-020, DEC-29) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (RCF-03, RCF-04, DEC-31.4): This matrix defines filter eligibility only. Display and export eligibility are separate. CSV columns obey RCF-03. PDF content obeys RCF-04: by mode, "show in summary" flag, applicable record type and authorised project scope. A field that is not filterable can still appear in outputs. A filterable field does not appear in every output. (revised 2026-12-02, N-020, DEC-29) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".
- C (CF-09, RCF-01, DEC-31.4): Retired fields are never offered. Portfolio viewers are never offered task fields or fields marked “Contributors only” (RCF-01). (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

---

## 8 Proposed dashboard layouts

P: These layouts make the confirmed reporting scope concrete for review. The preview uses illustrative data. Its spacing, sample content and field placement are not additional approved business rules. Each panel reads the same authorised, filtered current dataset.

| Dashboard | Proposed screen order and interaction |
| :---- | :---- |
| Portfolio | Header and project filters. Cards for projects, open projects, project tasks and blocked tasks. Project-status and task-state bars. P: A RAG count card or bar (M-09) next to the project-status chart. Five attention lists grouped by flag, each with its project count. Sortable project table. A project can possibly appear in several lists. Matching Completed/Cancelled projects remain in the chart/table. The project table shows each project’s RAG rating. (revised 2026-12-02, DEC-22) |
| Project | Project name, owner, manual status, priority and dates. RAG rating with its reason and date, shown apart from the attention labels. Applicable attention labels. Four task-state cards and bar chart. Latest written update. Unresolved risks/issues. Contributors and administrators can open permitted tasks/board. Viewer access stops at project details, updates, risks/issues and aggregate counts. (revised 2026-12-02, DEC-22) |
| Team | Team selector plus project, task-state and work-type filters. Four task-state cards and bar chart. Project/operational task counts. Blocked/unassigned lists. Sortable matching-task table. Include all matching task states, not only exceptions. This view is for contributors and administrators. |

Users can also group the portfolio dashboard by one organisation single-select field on projects (RCF-02).

C (PR-05, DEC-31.4): Show the RAG rating with text and a colour, never colour alone (refer to 01-work-management, PR-05). (added 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

### 8.1 Interaction and responsive behaviour

P: Keep filters visible and show generated/refreshed time. Use two chart/attention columns when space permits and a single column on small screens. Contain horizontal scrolling inside wide tables. A click on a project opens its permitted summary. When a user selects a card, the applied filter is shown. C (DEC-22, DASH-01, DASH-07): No hidden health score or automatic lifecycle change is introduced. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the last sentence was "P".

C (DEC-17, RT-06, DEC-28.7, DEC-31.4): Dashboards do not update live. They refresh on load and when the user selects Refresh (RP-05). The first release shows no “new changes” notice (RP-08 withdrawn, DEC-28). (revised 2026-12-02, DEC-17) (revised 2026-12-02, R-016, DEC-28) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

P: Place report actions beside the scope controls. C (DASH-03, DASH-05): Users choose the report, PDF or CSV, and a Summary/Detailed PDF option. C (AC-02): Viewer choices omit team reports and task details. C (DASH-06, EX-01): Preserve the full matching population through every export. C (DEC-10): Section 9.2 defines the common CSV conventions. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of the last four sentences was "P", and the text said "Section 9.2 defines the proposed common CSV conventions."

---

## 9 Portfolio report fields

C (DEC-10, selected by DEC-31.1): Field mapping for confirmed reporting choices, with no new mandatory capture fields. One CSV row per permitted matching project, using the common prefix followed by table keys in order. C (RCF-03, DEC-31.4): After the table keys, add the CSV columns for organisation fields on projects under RCF-03. (revised 2026-12-02, DEC-16) The cells marked P in the field table stay P. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the column heading was "Proposed definition and display rules".

| Fields and CSV keys | Definition and display rules |
| :---- | :---- |
| `project_id`, `project_name` | Stable project ID and full name, linked on screen. Both PDFs show the name. CSV retains the ID. |
| `description` | Optional existing description: full in project details, Detailed PDF and CSV. Summary omits it. |
| `owner_name` | Accountable owner's display name, shown throughout. It is distinct from risk responsibility or task assignment. |
| `status`, `priority` | Recorded manual lifecycle and priority. The five lifecycle labels are confirmed. The priority labels are Low, Medium and High (DEC-04). (revised 2026-12-03, DEC-31) Superseded by DEC-31: "Priority labels remain proposed." |
| `rag`, `rag_reason`, `rag_set_at`, `rag_set_by` | C: The manual RAG rating is shown, filtered and exported (DEC-22). P: The CSV keys are `rag`, `rag_reason`, `rag_set_at` and `rag_set_by`, after `priority`. `rag` is `red`, `amber` or `green`, or blank when not rated. `rag_reason` is the full reason text. `rag_set_at` is the UTC ISO time when it was set. `rag_set_by` is the display name of the person who set it. C (DEC-22, DEC-27): Screen and both PDFs show the rating and its reason. P: Screen and PDF show “Not rated” when there is no rating. (added 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker of "Screen and both PDFs show the rating and its reason." was "P". |
| `start_date`, `target_date` | Optional project dates, date-only. Screen/PDF show missing-date labels. CSV uses blanks for absent dates. |
| `update_at`, `update_author`, `update_text` | C (DEC-10, PUB-02 by DEC-02): Select the latest non-withdrawn update by immutable `progress_published_at` under PUB-02 (refer to 01-work-management). `update_at` is that publication time. Author and current corrected text accompany it. Full text on screen/Detailed/CSV, labelled extract in Summary. Editing time never changes selection or freshness. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". |
| `todo_count`, `in_progress_count`, `blocked_count`, `done_count`, `task_total` | Distinct eligible task counts. The total is the four-state sum. Numbers/current-state bars do not represent project completion percentages. |
| `risk_count`, `issue_count` | Separate unresolved risk and issue counts. Unresolved means Open or In Progress (DEC-10). (revised 2026-12-03, DEC-31) Superseded by DEC-31: "The Open/In Progress classification remains proposed." |
| `attention_eligible`, `past_target`, `upcoming_target`, `blocked_tasks`, `no_update`, `stale_update` | Five independent indicator booleans use M-02–M-05 (section 2). Only open, unarchived projects qualify. All five flags are false otherwise. |
| `archived` | Current archive flag, independent of lifecycle status. Identify included archived projects. |
| `cf_<key>` (one per active organisation field on projects) | Custom field values under RCF-03. Project custom fields do not apply, because project custom fields never target the project record (CF-02). (added 2026-12-02, DEC-16) |

### 9.1 Screen and PDF mapping

C (DEC-10, selected by DEC-31.1): Use sortable rows, cards, current-state bars and an attention list. Both PDFs include every matching project. Summary entries contain key fields, the RAG rating and its reason (DEC-22, DEC-27), dates, counts, indicators, latest-update extract/date and every unresolved record's kind/title/responsible person/status. Detailed adds full latest-update text and those records' full descriptions/action notes. Allow page continuation, with no top-items substitution. Custom fields appear in each PDF option under RCF-04. Detailed also shows the RAG rating and its reason. (revised 2026-12-02, DEC-16) (revised 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

### 9.2 Common CSV conventions

C (DEC-10, selected by DEC-31.1): Every CSV starts with `generated_at`, `reporting_tz`, `filters_json`, repeated on data rows. `filters_json` records applied filters and archive scope. Export all matching rows across pages. Use one header, no subtotal rows, UTC ISO timestamps, YYYY-MM-DD dates, true/false booleans, blank absent optional scalars and integer counts. Preserve Unicode/full text with quoting. C (RP-09, DEC-37.3): Formula protection obeys RP-09. (revised 2026-12-02, R-034) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of this sentence was "P". C (DEC-10): Filenames contain report name and UTC timestamp. Empty CSVs are header-only. The export dialog shows their applied scope. PDF choice never changes CSV content. Viewers receive permitted project/risk records and aggregates, never task IDs/details/assignees/discussion or team reports. P: Task IDs include `task_display_id`. (revised 2026-12-02, R-049) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

C (RCF-01, RCF-03, DEC-31.4): Custom field CSV columns follow the standard keys of each report. Their keys, order and value formats are defined in RCF-03. `filters_json` records custom-field filters by field key (RCF-01). Viewer CSVs leave out fields marked “Contributors only” (refer to 03-access-control, AC-23–AC-26). (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

---

## 10 Project summary report fields

C (DEC-10, selected by DEC-31.1): Reuse the ordered project CSV schema of the portfolio report (section 9) and the common conventions (section 9.2): exactly one row when the selected project matches filters and permissions. Related unresolved records appear on screen/PDF without multiplying the project CSV row. C (RCF-03, DEC-31.4): The RCF-03 CSV columns for organisation fields on projects follow the standard keys. (revised 2026-12-02, DEC-16) The cells marked P in the field table stay P. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the column heading was "Proposed definition and display rules".

| Fields and CSV keys | Definition and display rules |
| :---- | :---- |
| Project identity and purpose | `project_id`, `project_name` and optional `description` use existing values. Full description is available on screen and in Detailed/CSV. Summary omits it. |
| Accountable owner and lifecycle | `owner_name`, `status` and `priority` appear in the header and both PDFs. Task counts cannot change manual project status. |
| RAG rating | P: `rag`, `rag_reason`, `rag_set_at` and `rag_set_by`, as in the portfolio report (section 9). C (DEC-22, DEC-27): The header and both PDFs show the rating, its reason and its date. C (PR-05, DEC-31.4): Task data never changes the rating (refer to 01-work-management, PR-05). (added 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the cell had no marker under the P section introduction. |
| Project dates | `start_date` and `target_date` appear together with missing-date labels. These are project dates, never task due dates. |
| Latest written update | C (DEC-10, PUB-02 by DEC-02): `update_at`, `update_author` and `update_text` use the latest non-withdrawn record by `progress_published_at` and its current corrected text (refer to 01-work-management, PUB-02). Correction metadata does not determine latest. No remaining publication gives an explicit absence label. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P". |
| Task-state totals | `todo_count`, `in_progress_count`, `blocked_count`, `done_count` and `task_total` use eligible tasks. Viewers receive aggregates. Task drill-through requires contributor or administrator permissions. |
| Unresolved record totals | `risk_count` and `issue_count` stay separate, using the unresolved classification (Open or In Progress, DEC-10) from the portfolio report (section 9). (revised 2026-12-03, DEC-31) Superseded by DEC-31: "using the proposed unresolved classification". |
| Unresolved records: screen/PDF only | Show every unresolved record's kind, title, responsible person and status. Summary is compact. Detailed includes full descriptions/action notes. No CSV child rows. |
| Attention and archive fields | `attention_eligible` and five flags obey M-02–M-05 (section 2). `archived` is the current archive flag. Archived projects never qualify. There is no combined rating. |
| Organisation fields on projects | `cf_<key>` CSV columns under RCF-03. Screen and PDF obey RCF-04. (added 2026-12-02, DEC-16) |

### 10.1 Screen and PDF mapping

C (DEC-10, selected by DEC-31.1): Order identity/dates, counts/indicators, latest update, then unresolved records. P: The RAG rating comes after identity/dates in that order. C (DB-03, DEC-22): The RAG rating stays apart from the attention indicators. (revised 2026-12-02, DEC-22) C (DEC-10): Both PDFs preserve that population. Summary uses a literal latest-update extract of up to 500 Unicode characters, shortened at a word boundary when necessary. Always label it as an extract. Add an ellipsis only when text is omitted. Detailed/CSV contain full latest-update text. Never silently truncate Detailed narratives. Earlier updates and task discussion are outside these outputs. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Order identity/dates, RAG rating, counts/indicators, latest update, then unresolved records."

### 10.2 CSV, register and scope

C (DEC-10, selected by DEC-31.1): The project CSV contains full latest-update text and unresolved counts, without a nested register. Obtain individual records through the existing Risks and Issues CSV filtered to this project, and initialise its status filter to unresolved when opened here. Users can select Closed in that separate register, but embedded project lists remain unresolved. Combine the selected project with relevant standard filters. Explain a mismatch as an empty result instead of ignoring filters. The viewer boundary of the common CSV conventions (section 9.2) applies to all formats. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

---

## 11 Risks and issues report fields

C (DEC-10, selected by DEC-31.1): One CSV row per permitted matching risk/issue, using the common prefix (section 9.2) followed by table keys. Register filters can select Closed records, unlike the unresolved lists embedded in project summaries. C (RCF-03, DEC-31.4): After the table keys, add the organisation risk/issue field CSV columns under RCF-03. When the register has an explicit one-project scope (RCF-03), also add that project’s custom fields on risks/issues. (revised 2026-12-02, DEC-16) (revised 2026-12-02, R-029) The cells marked P in the field table stay P. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the column heading was "Proposed definition and display rules".

| Fields and CSV keys | Definition and display rules |
| :---- | :---- |
| `record_id`, `kind`, `title` | Stable record ID, Risk or Issue, and full title. Show kind/title throughout. Infer no severity, score or critical classification. |
| `project_id`, `project_name` | Parent project identity: permitted link on screen and PDF grouping. Group headings are not additional records. |
| `project_owner_name`, `project_status`, `project_priority`, `project_target_date` | Current project context in CSV and filters. Label the date Project target. PDF group headings show project name/owner. |
| `responsible_name` | Optional responsible person's display name. Unassigned on screen/PDF, blank in CSV. Never automatically substitute the project owner. |
| `status` | Record status, distinct from `project_status`. The labels are Open, In Progress and Closed (DEC-10). Show the recorded value throughout. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "Open/In Progress/Closed remain proposed labels." |
| `description` | Optional description: full through screen expansion, Detailed PDF and CSV. Summary omits it. |
| `action_notes` | Full notes reachable on screen. Summary shows a labelled extract of up to 500 characters (DEC-10). Detailed/CSV contain full text. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "Summary proposes a labelled extract up to 500 characters." |
| `created_at`, `updated_at` | Current metadata, not history. Register shows last update. Detailed/CSV include both timestamps. Summary can show the update date. |
| `project_archived` | Current parent-project archive flag. Apply archive scope and identify archived parents. Record closure is independent. |
| `cf_<key>` (organisation risk/issue fields, and project custom fields on risks/issues under an explicit one-project scope) | Custom field values under RCF-03. (added 2026-12-02, DEC-16) |

### 11.1 Filters and ownership

C (DEC-10, DB-05, selected by DEC-31.1): Provide project selection, kind and record-status filters alongside project owner, lifecycle status, priority, project RAG rating and target-date range. Label any additional responsible-person filter Risk/issue responsible person, separately from Project owner. Use an unresolved default, with explicit All/Closed selection available. A Closed selection must operate in both PDF modes and CSV. It does not change project-summary lists. (revised 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Propose an unresolved default".

C (RCF-01, DEC-31.4): The register also offers filters on organisation risk/issue fields of filterable types. C (RCF-07, DEC-37.3): It also offers filters on organisation fields on projects of filterable types (RCF-07). A filter on an organisation field on projects selects the records whose parent project matches. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last two sentences was "P". Superseded by DEC-31: "P: The register also offers filters on organisation risk/issue fields and organisation fields on projects of filterable types (RCF-01)."

### 11.2 Screen, PDF and access

C (DEC-10, selected by DEC-31.1): Sortable rows show project, kind, title, responsible person, record status and last update, with narrative expansion. Summary includes a concise entry for every matching record, and Detailed contains those same records with full descriptions/action notes and page continuation. Do not repeat whole project updates per record. CSV always contains full narrative text. Summary extracts use saved wording, never generated paraphrases. Multiple grants never duplicate records. Viewers can read permitted project records under the common viewer boundary (section 9.2 and 03-access-control, AC-02). (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

---

## 12 Team work report fields

C (DEC-10, AC-17 and AC-18 by DEC-01): Apply 03-access-control AC-18 team entry before AC-17 row filtering. C (AC-04, DEC-01, DEC-03, DEC-07, DEC-09): Row filtering by the C parts of AC-04 also applies after the team entry. P: Apply its additive routes and project inheritance. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Row filtering by AC-04 also applies after the team entry. AC-04 is P." P: Add `needs_active_assignee` to the CSV after `unassigned_outstanding` and label it separately on screen. It overlaps with Unassigned. Do not sum the two conditions. (01-work-management, ON-03). (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: Apply 03-access-control AC-18 team entry before AC-04/AC-17 row filtering." and "Add `needs_active_assignee` to the proposed CSV".

C (DEC-10, AC-02, AC-18 by DEC-01, selected by DEC-31.1): Contributors and administrators only, with required task/project access. Deny Portfolio viewers (refer to 03-access-control, AC-02 and AC-18). One CSV row per distinct matching task regardless of assignees/board appearances. Use the common prefix (section 9.2) followed by table keys. C (RCF-03, DEC-31.4): After the table keys, add the organisation task field CSV columns under RCF-03. When the report has an explicit one-project scope (RCF-03), also add that project’s custom fields on tasks. (revised 2026-12-02, DEC-16) (revised 2026-12-02, R-029) The cells marked P in the field table stay P. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P", and the column heading was "Proposed definition and display rules".

| Fields and CSV keys | Definition and display rules |
| :---- | :---- |
| `task_id`, `task_display_id`, `title` | Canonical ID and full title: linked on screen, with a concise entry for every matching task in both PDFs. C (DEC-10, DEC-31.5): `task_id` is the canonical ID that the API uses. P: `task_display_id` is the readable display ID, for example `T-1042` (DEC-26). C (DEC-26): The screen shows the display ID. P: Both PDFs show the display ID. CSV contains both. (revised 2026-12-02, R-049) (revised 2026-12-03, DEC-31) Superseded by DEC-31: "P: `task_id` is the canonical ID that the API uses." and the marker "P" of "Screen and both PDFs show the display ID." |
| `description` | Optional description: available in task detail, full in Detailed/CSV, omitted from Summary. Neither mode includes discussion. |
| `team_id`, `team_name` | One responsible team per task. Show its context and group PDFs by team without duplicating tasks. |
| `work_origin`, `project_id`, `project_name` | Project or Operational origin. Operational tasks have blank project CSV columns. Display Operational explicitly. |
| `project_owner_name`, `project_status`, `project_priority`, `project_target_date` | Current project context, blank for operational work. CSV includes it. Any displayed date is Project target, never a task deadline. |
| `status` | To Do, In Progress, Blocked or Done, shown throughout and used for current-state counts/bars. |
| `assignee_count`, `assignees_json` | Count unique stored assignees. CSV has one JSON array of `{user_id, name}`, sorted by `user_id`, or `[]`. Screen/PDF show all permitted names. Historical inactive references remain stored assignments. |
| `unassigned_outstanding` | No stored assignee and state not Done. Keep inactive references as stored assignments. P: Separately expose `needs_active_assignee` under ON-03 (refer to 01-work-management). Do not hide such work from remediation. (revised 2026-12-03, DEC-31) |
| `needs_active_assignee` | P: True when state is not Done and no stored assignee is an enabled eligible Contributor or administrator with current task access. Apply archive/filter scope. It can possibly overlap with `unassigned_outstanding`. Never sum them as distinct tasks. |
| `task_archived`, `project_archived` | Current archive flags. C (D-06, DEC-37.3): They obey the parent/child archive truth table in 01-work-management, D-06 (revised 2026-12-02, R-048). C (DEC-10): `project_archived` is blank for operational tasks. Display the selected archive scope. (revised 2026-12-03, DEC-31) Superseded by DEC-31: "Current archive flags under the parent/child archive truth table in 01-work-management, D-06". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "They obey the parent/child archive truth table" was "P". |
| `updated_at` | Current last-updated timestamp. It is neither the completion date nor the time spent in the present state. |
| `cf_<key>` (organisation fields on tasks, and project custom fields on tasks under an explicit one-project scope) | Custom field values under RCF-03. A project filter excludes operational tasks (section 12.2). So project custom field columns never apply to an operational task row. (added 2026-12-02, DEC-16) (revised 2026-12-02, R-029) |

### 12.1 Screen, PDF and counts

C (DEC-10, selected by DEC-31.1): Show state counts, project/operational split, blocked/unassigned-outstanding lists and a sortable complete task table. Summary includes counts and every matching task, not only exceptions. Detailed adds full optional descriptions for the same population. Calculate totals from distinct task IDs before assignee expansion. Never repeat project narratives/totals per task. Counts measure records, not effort, utilisation or capacity. Viewer denial includes pages, counts and downloads. (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

### 12.2 Filter semantics

C (DEC-10, DB-05, selected by DEC-31.1): Apply team, project, task-state and work-origin filters. An active project owner/lifecycle/priority/RAG/target-date filter excludes operational tasks because they lack a parent project. Label this effect. Operational plus a project filter yields an explained empty result, without ignoring either filter. Use AND across fields and OR within a multi-select. Exports include all matching tasks across screen pages. (revised 2026-12-02, DEC-22) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

C (RCF-01, DEC-31.4): The team report also offers filters on organisation task fields of filterable types (RCF-01). Organisation task fields apply to project and operational tasks alike. (added 2026-12-02, DEC-16) (revised 2026-12-03, DEC-31) Superseded by DEC-31: the marker was "P".

---

## 13 Changes from specification v1.11

### 13.1 Content moved here

| Source (spec v1.11) | Destination in this document | Notes |
| :---- | :---- | :---- |
| §20 Dashboard audiences and decisions (DB-01–DB-04, DASH-01–DASH-09) | Section 1 | Cross-references to AC IDs added |
| §21 Metric definitions and counting rules (M-01–M-08, DB-05, DB-06) | Section 2 | |
| §22 Report outputs and interaction (RP-01–RP-05) | Section 3 | RP-05 revised |
| §23 PDF content and export rules (PDF-01–PDF-03, FL-01, EX-01) | Section 4 | |
| §24 Current position reporting and data (CR-01–CR-03) | Section 5 | |
| §25 Development and reporting acceptance (RP-06, RP-07) | Section 6 | RP-06 revised. AT-42, AT-44–AT-50 moved to 06-delivery-and-acceptance. AT-43 moved to 03-access-control |
| §26 Proposed dashboard layouts | Section 8 | AT-51–AT-53 moved to 06-delivery-and-acceptance |
| §27 Portfolio report fields, common CSV conventions | Section 9 | Custom field CSV columns added |
| §28 Project summary report fields | Section 10 | Custom field CSV columns added |
| §29 Risks and issues report fields | Section 11 | Custom field CSV columns and filters added |
| §30 Team work report fields | Section 12 | Custom field CSV columns and filters added |

“Section N” references in the source were replaced with document and ID references. Word-conversion escapes were removed.

### 13.2 Revised and added requirements

| ID | Change | Decision |
| :---- | :---- | :---- |
| RP-05 | Revised. Automatic polling removed. Dashboards and reports do not update live and show a “New changes available — Refresh” notice (RT-06) | DEC-17 |
| RP-06 | Revised. “in Django” replaced by the FastAPI application service layer. Reporting uses the documented internal JSON API. External API access deferred | DEC-15, DEC-19 |
| RP-08 | Added. The change notice discloses nothing outside the user’s authorised scope | DEC-17 |
| RCF-01 | Added. Custom-field report filters | DEC-16 |
| RCF-02 | Added. Grouping by one organisation single-select field on projects | DEC-16 |
| RCF-03 | Added. Custom field CSV columns | DEC-16 |
| RCF-04 | Added. Custom fields in PDF options | DEC-16 |
| RCF-05 | Added. Custom fields never create attention flags | DEC-16 |
| RCF-06 | Added. Administrator-defined status fields alongside DASH-01 (open item OI-02) | DEC-16 |
| §8.1 interaction text | Revised. Dashboards are not live (RT-06) | DEC-17 |
| §9–§12 introductions, field tables, filter and PDF mapping text, common CSV conventions | Revised. Reference RCF-01, RCF-03 and RCF-04 | DEC-16 |
| DASH-01 | Revised. Existing project information plus the manual RAG rating. No calculated health rating or score. Old text kept in a “Superseded in part” note | DEC-22 |
| DB-03 | Revised. Flags are never combined into a calculated rating and are shown separately from the RAG rating. Old text kept | DEC-22 |
| DB-02.P | Revised. Project rows show the RAG rating | DEC-22 |
| DB-05, FL-01 | Revised. RAG rating (Red, Amber, Green, Not rated) added to the standard filters. Old DB-05 text kept | DEC-22 |
| M-09 | Added. Projects by RAG, separate from the attention indicators | DEC-22 |
| RCF-06 | Revised. The built-in RAG rating is the official rating. Other select fields are reported without calculation or highlighting. OI-02 closed | DEC-22 |
| §1 view table, §3 Portfolio status and Project summary rows | Revised. RAG rating shown. “No overall health rating” replaced by “no calculated health rating or score”. Old text kept | DEC-22 |
| §4 PDF note, §8 layouts, §9–§12 field tables, filters and PDF mapping | Revised. RAG CSV fields `rag`, `rag_reason`, `rag_set_at`, `rag_set_by` after `priority`. RAG in both PDFs, dashboards and filters. RAG count card or bar | DEC-22 |
| §3.1 sort sentence | Added. Sorting by custom fields applies only to boards. Report and dashboard tables keep DB-01 and RP-01 sorting | DEC-24 |
| §6.1 verification table | Revised. AT-47 described as “no calculated health rating”. AT-91 and AT-94 added | DEC-22 |
| Terminology | “Project field” changed to “project custom field”. “Organisation project field” changed to “organisation field on projects”. No rule change | — |

### 13.3 Changes for DEC-28 and the independent review (version 0.3)

| ID | Change | Decision or finding |
| :---- | :---- | :---- |
| RP-08 | Withdrawn. No dashboard or report “new changes” notice in the first release. ID and old text kept | R-016, DEC-28 |
| RP-05, §8.1 interaction text | Revised. Refresh on load and on Refresh only. Notice removed. Old RP-05 text kept | R-016, DEC-28 |
| EX-02 | Added. Supported maximum per report and mode, refusal of larger requests, never a partial file. Values to record from load tests | R-011, DEC-28 |
| RP-02, RP-03, EX-01, CR-03, §1.2 note | Revised. Size limits refer to EX-02 | R-011, DEC-28 |
| RP-09 | Added. CSV formula-escaping policy: typed columns unchanged, text cells escaped with one leading apostrophe, recovery rule | R-034 |
| RP-02, RCF-03, §9.2 | Revised. Formula protection refers to RP-09 | R-034 |
| RCF-07 | Added. Report × field-type filter matrix, including promoted fields | R-028 |
| RCF-01 | Revised. Refers to RCF-07 | R-028 |
| RCF-03, RCF-04, §11 and §12 introductions and field tables | Revised. Project custom fields only under an explicit, authorised one-project scope, chosen before results are read. Team work operational-blank wording corrected | R-029 |
| DB-06 | Revised. No portfolio team filter for Portfolio viewers | R-031 |
| §12 Team work fields, §9.2 viewer boundary | Revised. `task_display_id` added after `task_id`. Viewers never receive it | R-049 |
| §2 introduction, FL-01 archive paragraph, §12 archive row | Revised and added. Archive scope by reference to 01-work-management, D-06 | R-048 |
| §3 report table | Revised. Supersession note moved below the complete four-row table | R-052 |
| Header, About, related documents, §6.1 | Revised. Version 0.3, new IDs, D-06 and AT-120–AT-139 references | — |

### 13.4 Changes for the re-check (version 0.4)

| ID | Change | Decision or finding |
| :---- | :---- | :---- |
| Header | Version 0.4. Decision range DEC-15–DEC-29 | DEC-29 |
| M-04, FL-01 archive paragraph | An individually archived Blocked task never flags an open project, also under Include archived. Flags use unarchived tasks only | N-016, DEC-29 |
| EX-02 | Project PDF maxima also limit embedded risk/issue entries. These entries are in the tested envelope | R-011, DEC-29 |
| RCF-04 | PDF display by mode, summary flag, record type and authorised project scope. Separate from filter eligibility | N-020, DEC-29 |
| RCF-07 | Filter eligibility separated from display and export eligibility. Overstated output bullet replaced | N-020, DEC-29 |

### 13.5 STE-based (advisory) language pass, 2026-12-02

This pass changes the language only. It does not change requirements, scope, numbers, actors, IDs, status markers or revision markers. The text is STE-based (advisory). It is not STE-compliant (ASD-STE100 Issue 9).

- Level: advisory. Text type: descriptive (25 words maximum for each sentence). This document has no step-by-step procedures.
- Checker counts (`ste_check.py --mode descriptive`, body text before this section): before the pass, 109 errors and 148 review findings. After the pass, 1 error and 127 review findings.
- The remaining error is a semicolon in the quoted superseded DASH-01 text. Quoted superseded and withdrawn text is historical and was not rewritten. The pass changed only “via” to “through” in the DEC-17 note label, outside the quotation.
- The remaining review findings are accepted. They are of these types:
  - passive forms where the source does not state the actor
  - “-ing” words used as modifiers or names (reporting, matching, escaping, grouping, sorting, Editing time)
  - report names (Team work), the column label “Test IDs” and the screen label “help text”
  - “follow” in its approved meaning “come after”.
- Kept TN/TV words, in addition to the shared list in the brief:
  - metric, attention flag, attention list, count card, bar chart, register, dataset, drill-through
  - Summary, Detailed, Outstanding (labels)
  - timestamp, Unicode, UTF-8, spreadsheet, UTC, ISO, Europe/London
  - Python, Django, single-select, multi-select, checkbox.
- Term changes: “admin” became “administrator”. “see” for a cross-reference became “refer to”. “follow” in the meaning “obey” became “obey” or “use”. “above” and “below” for quantities became “more than” and “less than”.
- Deliberate deviations: British spelling is kept (organisation, behaviour, colour, initialise). Some requirement paragraphs have more than 6 sentences (6.6), because each requirement ID must stay with all of its text. The terse noun-phrase style in table cells is kept.
- Show and display are both used. Display ID and display name are field names, so this is not a change of term.

Changed C statements (confirmed text, and text without a marker under a C statement). The approver must examine each one:

| ID | Before | After |
| :---- | :---- | :---- |
| §1 view table, Portfolio row (no marker, under the §1 C statement) | For all admitted roles: permitted projects by lifecycle status and priority; dates, latest updates, risk/issue counts and the four task counts. Open a permitted project summary; Portfolio viewers receive no task or board links. The manual RAG rating is shown with its reason and date (DEC-22). | For all admitted roles: permitted projects by lifecycle status and priority, with dates, latest updates, risk/issue counts and the four task counts. Open a permitted project summary. Portfolio viewers receive no task or board links. The view shows the manual RAG rating with its reason and date (DEC-22). |
| §1 view table, Project row (no marker, under the §1 C statement) | The manual RAG rating is shown with its reason and date (DEC-22). Contributors/admins may open permitted tasks or the board. Project changes remain owner/admin actions. | The view shows the manual RAG rating with its reason and date (DEC-22). Contributors and administrators can open permitted tasks or the board. Project changes remain owner or administrator actions. |
| §1 view table, Team row (no marker, under the §1 C statement) | What work is waiting, underway, blocked or unassigned? For contributors/admins: … | Which work waits, is underway, is blocked or is unassigned? For contributors and administrators: … |
| DB-03 | The flags are shown separately from the manual RAG rating (DEC-22) and are never combined with it. | The system shows the flags separately from the manual RAG rating (DEC-22) and never combines them with it. |
| DASH-02 | C: Current position only; no historical comparisons or analytics capture. | C: Current position only. No historical comparisons or analytics capture. |
| DASH-03 | C: On-screen reports and PDF/CSV downloads on demand; no scheduled reporting. | C: On-screen reports and PDF/CSV downloads on demand. No scheduled reporting. |
| DASH-04 | C: Portfolio, project and team dashboards; all four report types in section 3 … | C: Portfolio, project and team dashboards. All four report types in section 3 … |
| DASH-05 | C: Choose Summary or Detailed at PDF generation; both options are included. | C: Choose Summary or Detailed at PDF generation. Both options are included. |
| DASH-06 | C: Standard filters; export all matching permitted records; no saved personal views. | C: Standard filters. Export all matching permitted records. No saved personal views. |
| DASH-07 | C: Planned, Active, On Hold, Completed and Cancelled; maintained manually. | C: Planned, Active, On Hold, Completed and Cancelled, maintained manually. |
| DASH-08 | C: Past target; 30-day targets; blocked; no update; update older than 14 days. | C: Past target, 30-day targets, blocked, no update and update older than 14 days. |
| §1.2 note on DASH-06 (no marker, refines DASH-06) | A request above the maximum is refused. | A request for more than the maximum is refused. |
| §1.2 note on DASH-01 and DASH-08 (no marker) | See RCF-05 and RCF-06 (section 7). | Refer to RCF-05 and RCF-06 (section 7). |
| M-02 (C part) | Missing targets satisfy neither date flag; show “No target recorded” … | Missing targets satisfy neither date flag. Show “No target recorded” … |
| M-04 (C part) | Flag an eligible project with at least one Blocked task; count the project once even when several tasks are blocked. | Flag an eligible project with at least one Blocked task. Count the project once, even when several tasks are blocked. |
| M-05 (C part) | Separate No written update from Update older than 14 days; task/grant edits do not refresh it. | Separate No written update from Update older than 14 days. Task/grant edits do not refresh it. |
| DB-05 (C part) | … and target-date range; team reporting also supports team, project, task state and project/operational work. | … and target-date range. Team reporting also supports team, project, task state and project/operational work. |
| §2.1 paragraph after DB-06 (C part) | Flags may overlap, so their counts must not be summed as distinct projects. Date filters do not reconstruct earlier states; reporting remains current position only. | Flags can possibly overlap. Thus, their counts must not be summed as distinct projects. Date filters do not reconstruct earlier states. Reporting remains current position only. |
| §3 introduction (C part) | Include all four report types below, using … | Include all four report types that follow, using … |
| §3.1 sort sentence (C, DEC-24) | (DEC-24, see 01-work-management, KX-11 and CF-15) | (DEC-24, refer to 01-work-management, KX-11 and CF-15) |
| PDF-01 | The unresolved lists below apply to project-summary sections. | The unresolved lists in the table that follows apply to project-summary sections. |
| PDF-01 table, Detailed row (Confirmed content) | Project-summary sections include unresolved risks/issues; the separate register follows its filters. Text may continue onto additional pages. | Project-summary sections include unresolved risks/issues. The separate register uses its filters. Text can continue onto additional pages. |
| EX-02 (C part) | A request above the maximum is refused with a clear message that suggests narrower filters. | A request for more than the maximum is refused with a clear message that suggests narrower filters. |
| §5 table, Updates and discussion row (no marker, under the §5 C statement) | PUB-01–PUB-03 (see 01-work-management) propose controlled progress revisions and withdrawal; current summaries read … | PUB-01–PUB-03 (refer to 01-work-management) propose controlled progress revisions and withdrawal. Current summaries read … |
| §5.2 introduction (C) | The former conditional history proposals RH-01–RH-03 are deferred by the current-position decision. | The current-position decision defers the former conditional history proposals RH-01–RH-03. |

Modals and meanings that the requester must check:

- §3 introduction (P): “Each output should identify …” became “must identify”. The pass read it as a proposed requirement, not as advice.
- §11 field table, `created_at` row (P): “Summary may show the update date” became “can show”. The pass read it as an optional permission.
- §8 Portfolio layout (P): “A project may appear in several lists” became “can possibly appear”. The pass read it as a possibility.
- PDF-01 table, Detailed row (C): “Text may continue onto additional pages” became “can continue”. The pass read it as a permission.
- DB-06 (P): “The filter would reveal which teams work in a project” became “The filter shows which teams work in a project”.
- New subjects for active voice: “Users can group …” (RCF-02, §8), “The view shows …” (§1 view table), “when the user opens a report …” (RP-05, P part). Each subject comes from the context. Please make sure that it is correct.

### 13.6 Changes for DEC-30 (version 0.5)

| ID | Change | Decision or finding |
| :---- | :---- | :---- |
| Header | Version 0.5. Decision range DEC-15–DEC-30. No requirement in this document changes | DEC-30 |
| Header, sections 1–12 | DEC-31 marker part 3 of 7. Decision range DEC-15–DEC-31, version unchanged. P to C where a selected DEC adopts or directly decides the rule. DEC-10 decides the field mappings in sections 9–12, FL-01, the reporting timezone, the update age and the Summary extract. The other sources are DEC-02, DEC-04, DEC-07, DEC-08, DEC-17, DEC-19, DEC-22, DEC-27, DEC-28 and DEC-31.4 (M-09, RCF-01–RCF-06). Mixed items split into C and P parts. Parts that wait for a scope-note ID (D-06, RCF-07, RP-09, EX-02) stay P. Parts whose source rule stays P also stay P: ON-03, AC-04, the `rag` key and format part, `task_display_id` and the dashboard layouts. Old markers and words kept in "Superseded by DEC-31" notes | DEC-31.1, DEC-31.2, DEC-31.4 |
| Section 7 EX-02, section 12 | DEC-31 consistency pass, after parts 1–7. EX-02: the load tests and their workloads are C (DEC-28.2, FIX-02 by DEC-14). Section 12: row filtering by the C parts of AC-04 is C. Its additive routes and project inheritance stay P. Old markers and words kept in "Superseded by DEC-31" notes | DEC-31.2, DEC-31.4 |
| Sections 2, 3, 5, 7, 8 and 12 | DEC-37 (2026-12-06). DEC-37.3 confirms the DEC-31.4 scope note. P to C for RP-09, RCF-07 and the EX-02 detail rules. P to C for the parts that waited for them: RP-02, RCF-01, RCF-03, section 9.2 and the RCF-07 cells. P to C for the parts whose only source is D-06:<br>- the section 2 archive sentences<br>- M-04 archived totals and DB-05 archive controls<br>- the FL-01 archive scope<br>- the archived records row and the archive flags row.<br>Still P: the EX-02 maximum values, the CR-01 metadata, the M-04 and FL-01 never-flag rule (N-016), `task_display_id` (R-049), the PDF layout sentence of RP-02 and the RP-09 list of supported spreadsheet clients. RP-09 is C / P. Old text kept in "Superseded by DEC-37" notes | DEC-37.3 |
