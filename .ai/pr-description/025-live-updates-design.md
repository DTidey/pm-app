## Summary
- Spec: `docs/specs/025-live-updates-design.md`. ADR: `docs/adr/0009-live-updates.md` (Status Proposed).
- A design packet for the live part of Increment 2. It changes no code, no requirement document, no ARCHITECTURE.md and no ADR-0008.
- It gives one design for RT-01-RT-07, NT-01-NT-03, AC-21, AC-27 and the SES-01 live rules, with a build plan in packets 026-033.
- The approver answers "Decisions for David". These answers approve the design. A later docs packet records the DEC. This packet records no DEC and marks nothing C.
- Recommended design:
  - Transport: one WebSocket per tab at `/api/v1/live`, subprotocol `pm.live.v1`, in the one API process.
  - Handshake: session cookie, `Origin` check and the CSRF token in a first `hello` message.
  - Events: identifier-only frames. Board topics carry `column.changed`. The task topic carries `task.changed`. The user topic carries `notifications.changed`.
  - Publishing: outbox rows in `run_protected_write()` under the DEC-37.10 lock. The hub in the API listens and reads the outbox directly. No worker, no Procrastinate.
  - Access: the check before send for every frame, with the `disclosure_revision` row and then the session row locked `FOR SHARE`. Re-check and closure after `access.changed` and `disclosure_changed`.
  - Session end: `NOTIFY session_ended` on sign-out. A failed session step at hand-off closes the connection. A re-examination after each `LISTEN` reconnect and a 5-second reconciliation cover a lost notification.
  - RT-03: the editor keeps its draft and base revision. A New task counter `change_revision` detects every committed change, including assignee changes. `updated_by` gives the name.
  - Team change: under AC-25 rule 20 a responsible-team change is an access change. Main does not bump `disclosure_revision` for it today. The design adds `access_change=True`, the bump and `access.changed`.
  - Notifications: new read routes under `/api/v1/me/notifications` and a live count. When the connection is down, polling every 60 seconds refreshes the count and an open inbox page.
  - Idle clock: the live endpoint and every poll are background traffic. A timer closes each connection at the session deadline. A delivery guard stops every frame at the idle deadline (30-second tolerance) and at the absolute deadline (no tolerance).
  - No broadcast: a control frame goes only to a view whose access result changed. An unrelated connected user receives no frame.
  - Clean-up: the API runs the outbox, 90-day notification and ended-session purges at start-up and every hour until the ADR-0008 worker exists.
  - Replacement gates: AT-100, AT-101, AT-104, AT-107 and AT-92 need team boards (Increment 3) or grant routes (Increment 4). The AT-106 scenarios of the N-002 gate need later features too. The spec splits each into its Increment 2 part and a later part. Decision 15 asks the approver to revise the gates.
  - AT-108: packet 034 runs the browser cases in Playwright before Increment 2 acceptance. Packet 035 adds the N-002 lock-order tests.

## Changes
- `docs/specs/025-live-updates-design.md` (new): sources, current state on main, the design (sections a-i, d2 and d3) and the build plan. Also the acceptance mapping with the replacement gates, decisions, risks, follow-ups and review rounds.
- `docs/adr/0009-live-updates.md` (new, CRLF): transport and publishing choice, Status Proposed.
- `.ai/pr-description/025-live-updates-design.md` (new): this draft.
- No `log/` entry and no `CHANGELOG.md` line. The validator counts `log/` as code. The spec's decision log holds the reasoning.

## Acceptance Criteria
- [x] AC1: One recommended option and at least one rejected alternative for each choice.
- [x] AC2: Every design statement has a basis: C with its ID, P with its source, or New.
- [x] AC3: Every name that the spec gives as existing is present on main at `b48b8c0`.
- [x] AC4: The build plan lists ordered packets with scope, migrations, acceptance tests and dependencies.
- [x] AC5: The acceptance mapping covers the rules and the DEC-37 replacement gates. It covers every AT-nn that names RT, AC-27, AC-29, live updates, reconnect, reorder or notifications.
- [x] AC6: "Decisions for David" covers the transport, the relay host, the ADR-0008 dependency, the polling interval and the idle-clock rule. Each has options, a recommendation and the effect.
- [x] AC7: ADR-0009 exists in the ADR-0008 format, with Status Proposed and CRLF line endings.
- [x] AC8: No code, requirement document, ARCHITECTURE.md or ADR-0008 changes.

## Decisions for David
1. Transport: A, WebSocket (recommended).
2. WebSocket library: A, `websockets==17.4` (recommended). B is `wsproto==1.3.2`.
3. Where the live path runs: A, the hub in the API reads the outbox directly (recommended).
4. ADR-0008 dependency: A, Increment 2 live does not wait for ADR-0008 (recommended).
5. Handshake protection: A, `Origin` check plus the CSRF token in `hello` (recommended).
6. Board event shape: A, column events on board topics, `task.changed` on the task topic only (recommended).
7. Polling interval: A, 60 seconds for the count and an open inbox page (recommended).
8. Closure at session end: every option keeps both SES-01 deadlines. A adds `NOTIFY session_ended`, a 5-second reconciliation and a re-examination after each `LISTEN` reconnect for sign-out and revocation (recommended).
9. Change detection and the name in "Changed by <name>": A, a New task counter `change_revision`, with `updated_by` for the name (recommended).
10. Outbox retention: A, 24 hours, purged by the API (recommended).
11. Notification routes and classes: A, under `/api/v1/me/notifications`, list `interactive`, count `background` (recommended).
12. Limits: A, the P values of ARCHITECTURE.md 6.8 and the New hand-off bounds (1-second send deadline, 50 frames or 256 KiB) (recommended).
13. Metrics: A, a summary log line now, the Prometheus endpoint later (recommended).
14. Live scope of Increment 2: A, project board, task detail and assignment notifications (recommended).
15. Replacement gates that need later features: A, revise the gates of DEC-37.11, DEC-37.12 and DEC-37.13 through the decision register (recommended).
    - Increment 2 runs the Increment 2 parts.
    - The team board parts go to Increment 3, and the AT-107 grant and project page parts to Increment 4.
    - The AT-106 scenarios go to the increments of their features.
    - AT-108 needs no revision (packet 034).
16. When the AC-25 rule 20 fix for a team change ships: A, a small fix packet now, before packet 026 (recommended).
17. How the periodic clean-up runs before the worker exists: A, inside the API process at start-up and every hour (recommended).

## Not in this PR (Follow-ups)
- The DEC in 07-decision-register with the answers to Decisions 1-17, the revised replacement gates for Decision 15 A, and a note on OI-13.
- `docs/reviews/gate-i2-evidence.md`, section 3.1: the gate rows of R-001, R-002, R-005, R-014, N-005 and N-002, for Decision 15 A.
- ARCHITECTURE.md section 5.1: the New `task.change_revision` column, if Decision 9 A.
- ADR-0008 "Context" and item 5: the purges run in the API until the worker exists, for Decision 17 A.
- ARCHITECTURE.md sections 3.2, 4.3 (items 4 and 7), 5.5, 6 (diagram, 6.1, 6.2, 6.3, 6.4, 6.6), 12.1 and 13.
- ADR-0008 "How it is used" item 3, "Validation" points 2 and 4, Related row and change history.
- 06-delivery-and-acceptance, the wording of the P outbox part of AT-133.
- The build packets 026-035, and the Decision 16 fix packet. Packets 026 and 031 add runtime role grants: USAGE on `outbox_pos` and the `outbox` grants, then `UPDATE (read_at)` and DELETE on `notification`.

## Security review
- No code changes, so no direct security impact.
- The design covers the handshake checks, the subscription checks and the check before send with the session row lock.
- It also covers secrets in logs and `NOTIFY` payloads, the new runtime grants and one new pinned dependency. The spec lists them under "Security considerations".

## Review rounds
- Round 1 (`e32c74a`): first version.
- Round 2: seven review findings fixed:
  1. The replacement gates are split, with Decision 15.
  2. The session row lock at hand-off.
  3. Recovery from a lost `session_ended` notification.
  4. The RT-03 notice for assignee changes.
  5. The fallback poll refreshes an open inbox page.
  6. The runtime role grants of packets 026 and 031.
  7. AT-96 and AT-132 in the mapping.
- Round 3: three review findings fixed:
  1. A responsible-team change is an access change (AC-25 rule 20), with Decision 16.
  2. RT-03 change detection uses a task counter, not activity order.
  3. Packet 034 for the AT-108 browser cases, and packet 035 plus Decision 15 for the N-002 gate.
- Round 4: four review findings fixed, and a full pass for the same kinds of gap:
  1. Control frames only for affected views.
  2. The delivery guard at the idle and absolute deadlines. Decision 8 rewritten.
  3. The notification purge with a trigger, an owner and a check. Decision 17.
  4. AT-29, AT-31, AT-120, AT-30, AT-34 and AT-69 in the mapping, and a table of periodic and recovery tasks.
- Round 5 (Hermes, David's PM-12 A): a bounded hand-off. A 1-second send deadline, a batch budget and a rollback stop a stalled client from holding the hand-off locks.
- Round 6 (Hermes, David's PM-13 A): the claims and the packet 027 test cover the stalled-send bound only. The total writer wait under contention stays the DEC-37.15 measurement in packet 033.

## Open items
The final Codex review found four gaps that this PR does not close. The spec lists them under "Risks and open items":
1. Late notifications below the loaded inbox cutoff (AT-64). Packet 031.
2. No invalidation from the 90-day notification purge (NT-03, RT-04). Packet 031.
3. The confirmed project-link case of AT-101 has no packet. The team-change case is additional coverage.
4. The operational-task part of AT-86 belongs in packet 028, not Increment 3.

## Checks
- `make lint`: pass (ruff, ruff format, mypy, import-linter 4 contracts kept, tsc, ESLint)
- `make test`: pass (pytest 2456 passed, Vitest 422 passed, web build, no-eval check)
- `.github/scripts/validate_pr.py` with a synthetic event for this branch: pass. The PR is docs-only, so the validator needs no test plan
- CRLF check of `docs/adr/0009-live-updates.md`: pass, 117 lines, all CRLF
- Names searched on main at `b48b8c0`: pass. Names marked New are proposals and do not exist yet
- `git diff --name-only origin/main...HEAD`: the spec, ADR-0009 and this PR draft only
