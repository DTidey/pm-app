# Triage of the independent review (GPT-6.2 Sol, 2026-12-02)

Raw review: `openai-review-raw.md` (55 findings: 15 High, 37 Medium, 3 Low). I spot-checked R-004, R-018, R-046, R-052 and R-053 against the documents, and all five are accurate.

**Summary:** I agree with 48 findings, would simplify the fix for 6, and disagree with 1 (accept the risk). Seven findings need a decision from you (section C).

## A. Agree: fix as recommended (no decision needed)

| Area | Findings | Fix |
|---|---|---|
| Live-event leaks | R-001, R-002, R-005, R-016 | Opaque per-connection resume tokens instead of a global `seq` to clients. Send "left board" only for cards already delivered to that connection. No rank values in events (send the actor-scoped order). Drop the dashboard "new changes" hint (RP-08) from the first release |
| Revocation timing | R-003, R-014 | Check access again when sending each event. Closure deadline of 5 s after an access change commits. The client purges cached data on partial access loss, sign-out or account switch |
| RAG history | R-004 | Owner/admin-only audience for RAG history, as DEC-27 says. Add a test |
| Exports | R-006, R-018, R-019, R-020, R-034 | Full mutation matrix for the disclosure revision (adds promotion and archive effects). Check revision and actor at publication. Clean up expired files in the export worker (the process that has the mount). Procrastinate is the only retry owner. Per-attempt temp paths. Snapshot time and size bounds. A defined CSV formula-escaping policy |
| Concurrency and authority | R-008, R-009, R-021, R-026 | A project-link move needs read access to the task as well as the ownership rules. Show what becomes visible before the move. Check authority inside the write transaction. Correct KX-10 "never conflicts" wording and send the intended column. One action-by-state matrix (closed and archived projects) |
| Relay | R-010, R-017, R-040 | Remove the "oldest open transaction" gate, which stalls live updates behind a long export snapshot. Idempotent relay steps with persisted progress. `/readyz` no longer depends on Redis: the app runs without live updates when Redis is down |
| Board order and sorting | R-022, R-023, R-024 | Defined paging guarantees. The server returns the sorted slice. While a sort is active, the non-drag reorder actions are off, and a cross-column drop goes to the bottom (same as Move to) |
| Field rules | R-028, R-029 | A report × field-type filter matrix. "One-project" means an explicit project filter, not a result that happens to contain one project |
| Viewers | R-031 | No portfolio team filter for viewers |
| Identity and operations | R-013, R-036, R-037, R-038, R-039 | Okta automation (if chosen) checks app assignment separately from user status. Operator-only bootstrap with last-administrator recovery. Documented `/auth` routes. WebSocket limits. Telemetry and log redaction (filters in URLs, OIDC codes) |
| Measurability and tests | R-041, R-042, R-044, R-045, R-046, R-047, R-048, R-049, R-050, R-051 | One live-update metric (saved acknowledgement → other browser, p95). A performance mix including reports. Increment and test mapping. DEC-27 applied at the requirement IDs and in tests. AT-99: Labels is not sortable. Named actors in tests. Archive truth table. Display-ID lookup rules. A live-message schema next to OpenAPI. A short usability checklist |
| Editorial | R-052, R-053, R-054, R-055 | A broken table in 02, stale pointers, ADR-0000 context wording, DEC-04 option text |

## B. Agree, with a simpler fix (sized for about 30 active users)

| Finding | Reviewer's fix | My proposal |
|---|---|---|
| R-025 rank generation | Server-only ranks, measured repair | Agree, and drop the matching npm library completely. This removes a cross-language consistency risk |
| R-027 field conversion | Migration states, staged definitions | At 50k tasks, a type conversion or option remap is one `UPDATE` in one transaction (seconds), so there is no mixed state to define. Batching only if measurement shows a need |
| R-015 PDF render isolation | Separate render boundary | A separate render process with no database credentials or network, receiving input over a pipe. No extra container unless the subprocess sandbox fails review |
| R-033 display-ID reuse after restore | External high-water mark | After a restore, advance each display-ID sequence by 1,000 before reopening. Simple, and enough at this scale |
| R-043 over-engineering | Choose essentials | Defer activity partitioning, rolling-deploy automation, Helm and extra observability services. One API replica plus a worker in the first release, with a short downtime per deploy outside working hours |
| R-012 restore reconciliation | Independent source, fail-closed | Ship access-administration audit events off-host (the 90-day security log in 04). After a restore, replay those events before reopening, and require fresh sign-in |

## C. Needs your decision

| # | Finding | Question | Recommended |
|---|---|---|---|
| 1 | R-007 | When a task moves to another project, what happens to its values in the old project's custom fields? | Remove them from the task. Keep them only in the administrator audit. They are never shown in the new project, even after promotion |
| 2 | R-011 | Exports promise "all matching records". What if a request exceeds the tested maximum? | Agree a supported maximum per report from load tests. Above it, refuse with a clear message and suggest narrower filters. Never a partial file |
| 3 | R-030 | Person fields: one person or several, and what the people picker shows | A per-field setting (single or multiple, at most 20). The picker shows name and team only, never email |
| 4 | R-032 | Sequential IDs (`T-1042`) let a user guess how many tasks were created elsewhere | Accept and record the risk. The value is negligible inside one organisation |
| 5 | R-012 | Who runs the post-restore access replay before reopening? | The development operational lead (already accountable for restore in 07). Recorded in the runbook |
| 6 | R-043 | One API replica in the first release (brief downtime per deploy) instead of two | Yes, one replica. Revisit if the availability target needs it |
| 7 | R-016 | Drop the "new changes — Refresh" hint on dashboards | Yes, drop it. Dashboards refresh on load and on Refresh |

## D. Disagree

| Finding | Reason |
|---|---|
| R-032 (as a defect) | Covered by C4. Accepted risk, not a defect |
