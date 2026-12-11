# GATE-I2 evidence record

| | |
|---|---|
| **Document** | `docs/reviews/gate-i2-evidence.md` |
| **Date** | 2026-12-04 |
| **Commit on main** | `e0fa890` (`e0fa8903d39a125465895f4b8afcfcbad51bee49`), after packets 001-009 |
| **Status** | Evidence for the approver. DEC-37 records the approver answers of 2026-12-05 and 2026-12-06 (sections 3, 4 and 7) |
| **Approver** | David Tidey (DEC-37.1) |

## 1. Purpose and scope

Increment 1 code is on main (packets 001-009). GATE-I2 in 06-delivery-and-acceptance, section 2.1, must pass before Increment 2 begins.

This record shows the position of each High finding that GATE-I2 names, and the evidence on main at commit `e0fa890`. The approver uses it to decide the gate.

This record does not decide the gate. DEC-37 (07-decision-register, section 5.16) records the approver answers of 2026-12-05 and 2026-12-06. The approved options and the approved deferrals are in section 3. Old text: "It records no approval, no option and no deferral. The approver records these items later."

DEC-36 (07-decision-register, section 5.15) lets the demo slice start before GATE-I2 passes. The demo slice is the first usable slice of 06-delivery-and-acceptance, section 2.4, without its live part. The demo slice records task activity for task creation and each status change (ACT-01, KX-08). GATE-I2 still applies to the rest of Increment 2. DEC-36 changes no status in this record. Refer to section 7, item 20. DEC-37.16 decides that packets 012 and 013 count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass.

## 2. How to read this record

### 2.1 Sources

- GATE-I2, GATE-I2.P and the deferral rule: 06-delivery-and-acceptance, section 2.1.
- The ten original High findings and their required disposition: 07-decision-register, section 3.
- DEC-30.1: the High findings R-001–R-015, N-001, N-002, N-005, N-007, N-008 and N-017 join GATE-I2. Each closes with its document fix and the matching foundation evidence (a test result or spike evidence).
- The review records: `docs/reviews/openai-review-raw.md`, `openai-review-triage.md`, `openai-recheck-raw.md` and `openai-recheck-triage.md`.
- The packet specs and test plans 001-009 in `docs/specs/` and `docs/test-plans/`, and the tests under `api/tests/`, `tests/` and `web/src/`.
- DEC-37 (07-decision-register, section 5.16): the approver answers, the approved options and the approved deferrals.

### 2.2 Status values

Each finding has exactly one status:

| Status | Meaning in this record |
|---|---|
| Settled: decision and evidence present | A selected DEC (C) decides the finding. Every item of evidence that the register requires before Increment 2 exists on main |
| Decision present, evidence missing | A selected DEC (C) decides the core of the fix. The documents place evidence before GATE-I2, and main does not have it yet |
| Evidence present, approval missing | Main has the evidence, but no selected DEC or C rule decides the fix |
| Open: needs an option or an approved deferral | No selected DEC or C rule decides the core of the fix. The fix rule is P |
| Later increment: needs an approved deferral | A selected DEC (C) decides the fix. Only a later increment can give the foundation evidence, because the feature comes in that increment |

Note (2026-12-06, DEC-37): the five values do not include "deferral approved". A row with an approved deferral keeps its status value and adds "Deferral approved" with the DEC-37 part. Section 3.1 lists each deferral with its owner, reason, impact and replacement gate (DEC-37.2).

### 2.3 Facts that apply to every row

- Approver: David Tidey is the approver of DEC-01–DEC-36 (DEC-37.1). David Tidey holds the roles Service product owner, Development technical lead, Identity owner and Information owner. Old text: "every decision DEC-01–DEC-36 has the approver \"To record\" (07-decision-register, section 1). The requester selected them. This record does not say whether a selection counts as an approval. Refer to item 18 in section 7."
- "Evidence" means a test on main at commit `e0fa890` that this record read. A test reference has the form `file::test name`. A Vitest reference gives the file and the test title in quotes.
- The rows TS-02, R-010, R-015, N-007 and N-008 also cite the ADR-0008 spike on main at commit `27233e7`. Its record is `docs/reviews/adr-0008-spike.md`. A spike test reference starts with `spikes/adr-0008/tests/`.
- The rows R-003 and N-001 also cite spike point 11, the check before send (packet 014, merged as `70fd026`, PR #38). Its record is `docs/reviews/check-before-send-spike.md`. The rows R-001, R-003, R-010 and N-001 therefore cite evidence after commit `e0fa890`.
- "None" in the evidence column means that main has no code or test for the fix.
- The increments come from 06-delivery-and-acceptance, section 2.3, and the planned increment column of the index in section 5.2.

### 2.4 N-003

The re-check rates N-003 as High (07-decision-register, section 8.6, "Seven are High"). DEC-30.1 lists only six re-check findings and leaves out N-003.

The register treats N-003 as removed by the simplification S1, that is DEC-29.1 (07-decision-register, section 5.8, DEC-29.1 "Finding" column, and section 8.6). N-003 is therefore not a GATE-I2 finding, and this record does not list it in section 3. 03-access-control applies the N-003 document change to the AC-29 row and section 2.9 rules 2, 4 and 7.

## 3. High findings

Abbreviations in the table: "01" to "07" are the requirement documents. "ARCH" is `docs/ARCHITECTURE.md`. "ADR-0008" is `docs/adr/0008-job-queue.md`. "§" means section.

| Finding | Short title | Required disposition / evidence | Decision that settles it | Document fix | Foundation evidence on main (`e0fa890`) | Status |
|---|---|---|---|---|---|---|
| GI-01 | Operational-task and team-board visibility | Service product owner. Selected visibility matrix for operational tasks and team boards, with the assignment and transfer effects (07 §3) | DEC-01 (C, selected by DEC-31.1) | 03 AC-17, AC-18 (C). 07 §8.1 GI-01 row | Not required before Increment 2: the finding needs a selection. Related code: `api/tests/test_authorize.py::test_team_board` (the AC-18 decision) | Settled: decision and evidence present |
| GI-02 | Correction and withdrawal of published content | Service product owner and information owner. Selected correction and withdrawal policy, audit audience and freshness semantics. Read and export suppression cases defined (07 §3) | DEC-02 (C, selected by DEC-31.1) | 01 PUB-01–PUB-03 (C). 03 AC-20 (C), §2.9 rule 9 (C part). 02 M-05, M-06 and the update field mappings (C) | Not required before Increment 2: the finding needs a selection and defined cases. PUB-03, M-05 and M-06 define the read and export suppression as rules. The feature comes in Increment 4 (AT-02, owner manages project records) | Settled: decision and evidence present |
| SU-01 | Title and ID search | Service product owner. Approved search scope, record types, actor-scoped results and counts. Implementation increment assigned (07 §3) | DEC-03 (C, selected by DEC-31.1) | 01 FND-01. 06 §2.3, Increment 2 ("selected search/My tasks basics") | Not required before Increment 2. Increment 2 is assigned | Settled: decision and evidence present |
| SU-02 | Fixed My tasks | Service product owner. Approved fixed My tasks scope, defaults and access behaviour. Not a saved personal view (07 §3) | DEC-03 (C, selected by DEC-31.1) | 01 MY-01. 06 §2.3, Increment 2 | Not required before Increment 2 | Settled: decision and evidence present |
| SU-03 | In-app notifications | Service product owner. Approved channel, event and recipient rules, visibility rules and increment (07 §3) | DEC-03 (C, selected by DEC-31.1). DEC-17 (C) for live delivery | 01 NT-01–NT-03, RT-04. 06 §2.3, Increments 2 and 3 (AT-64) | Not required before Increment 2. Increments 2 and 3 are assigned | Settled: decision and evidence present |
| TS-01 | Identity by issuer and subject | Development technical lead with identity owner. No email matching. Foundation tests cover issuer/subject identity, email change and reuse, and concurrent admission (07 §3) | DEC-06 (C, selected by DEC-31.1). The library Authlib stays P | ARCH §4.2 ID-01 (C) | Present. Refer to section 5.1. For example `api/tests/test_identity.py::test_changed_email_keeps_one_profile` and `api/tests/test_identity.py::test_concurrent_callbacks_make_one_profile` | Settled: decision and evidence present |
| TS-02 | Export execution topology | Development technical lead. Approved topology, limit strategy and failure contract, with representative feasibility evidence. Numeric limits before Increment 6 (07 §3) | DEC-08 (C, selected by DEC-31.1). DEC-34.1 (C): the periodic check of running exports. DEC-34.2 (C): the separate render container. Procrastinate and WeasyPrint stay P. The recovery action, the render container image, transport and limits stay P. DEC-37.13 (C): export milestone 1 is approved on spike points 1-4, 6, 7 and 9 and on DEC-34 | ARCH §7, JOB-01–JOB-05, §7.3 and §7.6 (DEC-34). ADR-0008, "Validation result". 06 §2.1, export milestone 1 | Partial, spike at `27233e7`. Point 1 Pass: `spikes/adr-0008/tests/test_v01_stack.py::test_request_to_published_file`. Point 5 Partial: the 4 tests of `test_v05_export_recovery.py` pass, for example `test_killed_during_render_is_recovered` and `test_worker_killed_every_attempt_stops_at_budget`. Point 8 Fail: `test_v08_slow_attempt.py::test_obsolete_completion_then_newer_attempt_killed` is a strict XFAIL. The export stays `running`. Point 10 Fail: `test_v10_sandbox.py::test_render_subprocess_sandbox`. The DEC-34 fixes are not built, so their evidence is missing. Main has no export code. Deferred to before Increment 6: spike points 5, 8 and 10 run again with a pass (DEC-37.13) | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |
| TS-03 | One policy boundary | Development technical lead. Canonical policy module and selector contract, entry-point inventory and passing foundation deny and non-disclosure cases (07 §3) | DEC-07 (C, selected by DEC-31.1) | ARCH §4.5 POL-01–POL-03 (C) | Present for projects and teams. Refer to section 5.2. For example `api/tests/test_projects_api.py::test_invisible_project_same_as_missing` | Settled: decision and evidence present |
| DR-01 | Increment 2 default register | Service product owner and development technical lead. Accepted default register with IDs, authority, rationale and decision dates (07 §3) | DEC-31.1 (C) selects DEC-01–DEC-14. DEC-37.6 (C): the rationale | 07 §4 (status and Rationale columns), 07 §8.4 DR-01 row | 07 §4 holds the IDs, the owner roles (authority), the due gates, the selected options, the date 2026-12-02 and the rationale (DEC-37.6). The approver is David Tidey, 2026-12-05 (DEC-37.1). Old evidence: "The rationale is missing: 07 §4 has no rationale field for DEC-01–DEC-14. The approver is \"To record\"" | Settled: decision and evidence present. Old status: "Decision present, evidence missing" |
| DR-02 | Clean-checkout sign-in and production refusal | Development technical lead. Clean-checkout local sign-in demonstration and production refusal of development identity configuration. Real-Okta release test planned (07 §3) | DEC-06 (C, selected by DEC-31.1). DEC-35 (C): the 2026-12-05 run counts as the second developer's run. DEC-37.7 (C): the approver accepts option B | ARCH §12.8 LOCAL-01, LOCAL-02 (C / P) | Production refusal: present (section 5.3). Automated Dex sign-in: present. Manual demonstration by a second developer: recorded on 2026-12-05 at commit `63c0353`, "Pass with deviations" (section 6.3). The requester chose option B of section 7, item 17. Packet 011 merged as `3f904a1` (PR #34). The re-run of step 6 as written passed on 2026-12-05 at `3f904a1` (section 6.3). Real-Okta test: planned for Increment 7 | Settled: decision and evidence present |
| R-001 | Global sequence numbers reveal hidden activity | Document fix and foundation evidence (DEC-30.1) | DEC-29.1 (C): invalidation-only events, no client sequence, no replay | 03 AC-27 (rule 14 replaced). ARCH §6.2, §6.5 | Present for the outbox ordering, spike at `27233e7` (DEC-37.13). Point 7 Pass: `spikes/adr-0008/tests/test_v07_open_transaction.py::test_open_transactions_hold_back_nothing`. Point 4 Pass: `test_v04_latency.py::test_commit_to_hub_delay_under_burst`. These are the ARCH §16 outbox ordering and open-transaction evidence. Main has no live hub. AT-100 (C, no client sequence) is deferred to Increment 2. Old evidence: "None. Main has no outbox or live hub. ARCH §16 places the outbox ordering test before GATE-I2 (ADR-0008 validation 7). AT-100 (C) is Increment 2" | Later increment: needs an approved deferral. Deferral approved (DEC-37.13, section 3.1). Old status: "Decision present, evidence missing" |
| R-002 | Removal events name undelivered tasks | Document fix and foundation evidence (DEC-30.1) | DEC-29.1 (C): an event names only a task that the recipient can read | 03 AC-27 (rule 12 replaced). 01 RT-07. ARCH §6.3 | None. AT-101 (C). The live board comes in Increment 2 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-003 | No defined release boundary at revocation | Document fix and foundation evidence (DEC-30.1) | DEC-29.3 (C): check against committed access state before hand-off. The 5-second closure value stays P. DEC-37.14 (C): spike point 11 is the foundation evidence. The window of case h is part of the accepted boundary | 03 AC-27 rules 5, 18 and 24. ARCH §6.3 (with the three case-h rules and READ COMMITTED, DEC-37.14), §6.4 | Present, spike point 11 (packet 014, `docs/reviews/check-before-send-spike.md`). Cases a-d, g and the five adversarial cases Pass. `spikes/adr-0008/tests/test_v11_check_before_send.py::test_case_d_race_loop`: 61,500 frames, and no frame of a revoked user reached the socket after its revocation commit. `test_case_g_closure_after_access_changed`: closure in at most 13.68 ms through the relay. Case h Partial: `test_case_h_backend_dies_before_handoff`. A backend death after the confirmation reply lets one frame out after the commit. The failed COMMIT closes the connection. DEC-37.14 makes this window part of the accepted boundary. AT-102 (C / P) still runs in Increment 2. Old evidence: "None. ARCH §16 places \"the check before send\" before GATE-I2. AT-102 (C / P) is Increment 2" | Settled: decision and evidence present. Old status: "Decision present, evidence missing" |
| R-004 | RAG history audience | Document fix and foundation evidence (DEC-30.1) | DEC-27 clause 3 (C): full RAG history for the owner and administrators only | 01 PR-05. 03 AC-10 note 6. ARCH §5.1 | None. AT-103 (C). The RAG rating comes in Increment 4 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-005 | Rank values in live events | Document fix and foundation evidence (DEC-30.1) | DEC-29.1 (C). The rank and sort design (C, DEC-31.4) keeps ranks on the server | 01 KX-10. 03 AC-08 notes 12-14. ARCH §5.3 | None. AT-104 (C), AT-92 (C / P). Manual card order comes in Increment 2 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-006 | Incomplete export invalidation | Document fix and foundation evidence (DEC-30.1) | DEC-08 (C, JOB-04 disclosure revalidation). DEC-29.2 (C, revision check at publication). The child-record effect (D-06) is C (DEC-37.3). Old text: "The child-record effect (D-06) stays P" | 03 AC-25 rules 20-21. ARCH JOB-04, §7.3, §7.5 | None. The `disclosure_revision` table exists (packet 008), but main has no export. AT-78 (C) is Increment 6. DEC-37.4 adopts it. Old text: "AT-78 (P) is Increment 6" | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-007 | Dormant custom values after a project move | Document fix and foundation evidence (DEC-30.1) | DEC-28.1 (C). The move preview and the activity entry of CF-17 are C (DEC-37.3). Old text: "The move preview and the activity entry of CF-17 stay P" | 01 CF-17, CF-14. 03 AC-25 rule 23 | None. AT-123 (C, DEC-37.3). Custom fields come in Increment 3. Old text: "AT-123 (C / P)" | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-008 | Project-link move authority and disclosure | Document fix and foundation evidence (DEC-30.1) | DEC-01 (C) for an operational source task (AC-17). DEC-37.8 (C): the source read check, the same response and the disclosure preview (03 §2.1). Old text: "None for the source read check, the same response and the disclosure preview: P (03 §2.1)" | 03 §2.1 (C, DEC-37.8). 01 §6.4 | None. AT-105 (C, DEC-37.8). Task links come in Increment 2. Deferred to Increment 2 feature acceptance (DEC-37.8) | Later increment: needs an approved deferral. Deferral approved (DEC-37.8, section 3.1). Old status: "Open: needs an option or an approved deferral" |
| R-009 | Write authority under concurrent policy change | Document fix and foundation evidence (DEC-30.1) | AC-28 (C, DEC-37.3). DEC-29.4 (C) decides the lock order. §2.8 rule 7 is C (BK-02, DEC-05). Old text: "AC-28 is P, a scope-note ID of DEC-31.4. DEC-29.4 (C) decides only the lock order" | 03 AC-28, §2.8. ARCH §4.5 | Partial: the packet 008 helper. `api/tests/test_protected_write.py::test_waits_for_access_change`, `api/tests/test_protected_write.py::test_access_change_waits_for_write`, `api/tests/test_protected_write.py::test_rereads_actor`. AT-106 (C, DEC-37.3) needs write endpoints (Increment 2). Deferred to Increment 2 feature acceptance (DEC-37.9). DEC-47.2 splits this gate. Each AT-106 scenario is due in the increment of its feature (section 3.1) (revised 2026-12-11, DEC-47.2). Old text: "AT-106 (P)" | Later increment: needs an approved deferral. Deferral approved (DEC-37.9, section 3.1). Old status: "Open: needs an option or an approved deferral" |
| R-010 | Oldest-transaction gate blocks the relay | Document fix and foundation evidence (DEC-30.1) | DEC-37.10 (C): ARCH §6.2 "Ordering without a global gate" is C. The 50 ms review value stays P. DEC-30.2 (C) decides the fan-out. Old text: "None. The requester accepted the triage fix (07 §8.5). ARCH §6.2 marks \"Ordering without a global gate\" P. DEC-30.2 (C) decides only the fan-out" | ARCH §6.2. ADR-0008 "How it is used" item 2 and validation 7 | Present, spike at `27233e7`. Point 7 Pass: `spikes/adr-0008/tests/test_v07_open_transaction.py::test_open_transactions_hold_back_nothing`. Moves p95 75.14 ms, access change closed in 0.011 seconds, export admitted in 0.074 seconds. Point 4 Pass: `test_v04_latency.py::test_commit_to_hub_delay_under_burst`, commit to hub p95 42.64 ms (target 100 ms). The outbox lock wait under a burst had a p95 of 251-258 ms, above the 50 ms review value of ARCH §6.2 (P). DEC-37.10: this burst is a stress case far above the workload, not a breach. The paced p95 was 2.26 ms. A new check measures the lock wait again at the FIX-02 workload before the Increment 2 live-update acceptance. Old text: "The spike record leaves this to the approver (follow-up 8)" | Settled: decision and evidence present. Old status: "Evidence present, approval missing" |
| R-011 | Export capacity contract | Document fix and foundation evidence (DEC-30.1) | DEC-28.2 (C). DEC-08 (C) three export milestones. EX-02 is C (DEC-37.3), except the maximum values from the Increment 6 load tests. Old text: "EX-02 keeps P parts (scope-note ID)" | 02 EX-02. ARCH JOB-02. 06 §2.1 export milestones | None. AT-125 (C / P). Load tests come in Increment 6 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-012 | Restore reconciliation source | Document fix and foundation evidence (DEC-30.1) | DEC-28.5 (C). DEC-29.6 (C) for the display-ID mark. OPS-03 is C (DEC-37.3). Old text: "OPS-03 keeps P parts (scope-note ID)" | 04 OPS-03. ARCH §12.5. 07 §7 restore row | Partial: `api/tests/test_operator.py::test_sessions_purge` (fresh sign-in after a restore). AT-127 (C, DEC-37.3) is Increment 7. Old text: "AT-127 (C / P)" | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-013 | Okta leaver automation | Document fix and foundation evidence (DEC-30.1) | DEC-31.3 (C): no automation, AT-135 not adopted. DEC-09 (C): manual action within one business day | 04 OPS-02. ARCH §4.4. 06 AT-135 (not adopted) | Partial: local suspension. `api/tests/test_sessions.py::test_suspension_revokes_all_sessions`, `api/tests/test_sessions.py::test_suspended_user_refused_on_open_session`. Process and staging evidence before pilot (DEC-09). AT-30 is Increment 7 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| R-014 | Client purge after partial access loss | Document fix and foundation evidence (DEC-30.1) | AC-29 (C, DEC-37.3). DEC-29.5 (C) decides sign-out and account switch. Old text: "AC-29 P parts, a scope-note ID of DEC-31.4. DEC-29.5 (C) decides only sign-out and account switch" | 03 AC-29, §2.9. 01 RT-02, RT-03, RT-07. ARCH §6.6 | Partial, sign-out only: `web/src/api.test.ts` "clearBrowserState empties storage and the history state". Partial access loss needs live views (Increment 2). AT-107 (C, DEC-37.3). Deferred to Increment 2 feature acceptance (DEC-37.11). Old text: "AT-107 (C / P)" | Later increment: needs an approved deferral. Deferral approved (DEC-37.11, section 3.1). Old status: "Open: needs an option or an approved deferral" |
| R-015 | Render subprocess isolation | Document fix and foundation evidence (DEC-30.1) | DEC-08 (C, JOB-05: limit the render subprocess). DEC-34.2 (C): the separate render container with `network_mode: none`, no secrets and input over a pipe or socket. The image, the transport details and the limits stay P. DEC-37.13: the ARCH §16 "render sandbox decision" is DEC-34.2 | ARCH §7.6 JOB-05, §12.1. ADR-0008 JOB-05 row, validation 10 and "Validation result" | Spike at `27233e7`, point 10 Fail: `spikes/adr-0008/tests/test_v10_sandbox.py::test_render_subprocess_sandbox`. Under the Docker default profiles the namespace sandbox did not start (`EPERM`). The fallback mechanism check (`--network none`, no secret mounted) held. It is a mechanism check, not a render container. The render container of DEC-34.2 is not built, so its evidence is missing. Deferred to before Increment 6: point 10 run again on the render container (DEC-37.13) | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |
| N-001 | Observed revision is not committed revision | Document fix and foundation evidence (DEC-30.1) | DEC-29.3 (C). DEC-37.14 (C): spike point 11 is the foundation evidence | 03 AC-27 rules 5 and 18. ARCH §6.3 (READ COMMITTED, DEC-37.14), §6.4 | Present, spike point 11 (packet 014, `docs/reviews/check-before-send-spike.md`). Case d Pass: `spikes/adr-0008/tests/test_v11_check_before_send.py::test_case_d_race_loop`. With the committed revision under `FOR SHARE`, the race loop found no violation. Case e Pass: `test_case_e_observed_revision_race_loop`. With an observed revision (the v0.5 design), the same loop found 810 frames delivered after the revocation commit. The case-h window is part of the accepted boundary (DEC-37.14). Old evidence: "None. ARCH §16 places \"the check before send\" before GATE-I2" | Settled: decision and evidence present. Old status: "Decision present, evidence missing" |
| N-002 | Conflicting lock rules | Document fix and foundation evidence (DEC-30.1) | DEC-29.4 (C): project, then board column, then task. No lock upgrades | ARCH §4.5 (stated once), §5.3, §7.5 | Partial, project rows only: `api/tests/test_protected_write.py::test_lock_order`, `api/tests/test_protected_write.py::test_opposite_order_does_not_deadlock`, `api/tests/test_protected_write.py::test_adversarial_unsorted_order_blocks`. Main has no column or task locks. Deferred to Increment 2: the lock-order tests extend to column and task rows, with AT-106 (DEC-37.13) | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |
| N-005 | Resume does not identify the delivered set | Document fix and foundation evidence (DEC-30.1) | DEC-29.1 (C): no resume token. After a reconnect the client refetches its open views | 03 AC-27 rule 15. 01 RT-07. ARCH §6.5 | None. AT-101 (C) reconnect case. The live board comes in Increment 2 | Later increment: needs an approved deferral. Deferral approved (DEC-37.12, section 3.1) |
| N-007 | Clean-up can unlink a file before publication | Document fix and foundation evidence (DEC-30.1) | DEC-29.2 (C): export files in PostgreSQL, publication in one transaction, no volume | ARCH JOB-03, §7.3, §7.5. ADR-0008 validation 8. 07 OI-11 (logical backups) | Partial, spike at `27233e7`, point 8 Fail (the obsolete completion case). `spikes/adr-0008/tests/test_v08_slow_attempt.py::test_obsolete_attempt_never_publishes`: the obsolete attempt stored no file and left no temporary file. `test_expiry_sixty_minutes_after_publication`: the file at 61 minutes was deleted, the files at 59 and 0 minutes stayed. `test_backups_hold_no_export_file_data`: no `export_file` data in the physical backup and in a logical backup with `--no-unlogged-table-data`. A default `pg_dump` holds the data. The backup options of the central service are open (OI-11). Deferred to before Increment 6: point 8 must pass with the DEC-34.1 check (DEC-37.13) | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |
| N-008 | A superseded export attempt can publish | Document fix and foundation evidence (DEC-30.1) | DEC-29.2 (C): publication checks the attempt number and the disclosure revision. DEC-34.1 (C): the periodic check recovers an export whose job an obsolete attempt completed | ARCH §7.3. ADR-0008 validation 8 and "Validation result" | Partial, spike at `27233e7`, point 8 Fail. `spikes/adr-0008/tests/test_v08_slow_attempt.py::test_obsolete_attempt_never_publishes`: the obsolete attempt did not publish, one file from attempt 2. `test_late_claim_keeps_newer_attempt`: the late claim changed nothing. `test_obsolete_completion_then_newer_attempt_killed` is a strict XFAIL: the obsolete attempt completed the job, and the export stayed `running` after the newer attempt died. The DEC-34.1 check is not built, so its evidence is missing. Deferred to before Increment 6 (DEC-37.13) | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |
| N-017 | Browser navigation state after sign-out | Document fix and foundation evidence (DEC-30.1) | DEC-29.5 (C) | 03 AC-29 (C part), §2.9. ARCH §6.6 | Partial: `web/src/api.test.ts` "sign-out posts the CSRF token, clears state, then shows the signed-out page". `api/tests/test_me.py::test_no_store_on_api_and_auth`. Browser evidence for Back after sign-out (packet 015, PR #43, merge commit `ed06be1`): `e2e/tests/back-after-sign-out.spec.ts`, run by `make e2e-dev`. The packet 015 PR draft records its passes. It covers restores from the back-forward cache and a `pushState` entry. On each page it checks that no project name, task title, user-bar identity text or "Sign out" appears. Limit: the test reads the page text at the first frame after `pageshow`. A frame that the browser keeps from before the cache is not visible to the test. Two tabs, Forward and an account switch are not tested (AT-108). Open item OI-16 asks whether a smoke test result counts as gate evidence. Deferred to Increment 2 acceptance, AT-108 (C, DEC-37.3) (DEC-37.13). Old text: "Two tabs, Back and Forward and an account switch are not tested (test plan 007, AT-108)" | Decision present, evidence missing. Deferral approved (DEC-37.13, section 3.1) |

Counts per status (2026-12-06, DEC-37):

| Status | Count | Findings |
|---|---|---|
| Settled: decision and evidence present | 12 | GI-01, GI-02, SU-01, SU-02, SU-03, TS-01, TS-03, DR-01, DR-02, R-003, R-010, N-001 |
| Decision present, evidence missing | 6 | TS-02, R-015, N-002, N-007, N-008, N-017. Each has an approved deferral (section 3.1) |
| Evidence present, approval missing | 0 | |
| Open: needs an option or an approved deferral | 0 | |
| Later increment: needs an approved deferral | 13 | R-001, R-002, R-004, R-005, R-006, R-007, R-008, R-009, R-011, R-012, R-013, R-014, N-005. Each has an approved deferral (section 3.1) |
| Total | 31 | |

A status changes only when a DEC-37 decision changes what section 2.2 measures. An approved deferral alone does not change a status. Each changed row has an "Old status" note.

Old counts (2026-12-05): Settled 8 (GI-01, GI-02, SU-01, SU-02, SU-03, TS-01, TS-03, DR-02). Decision present, evidence missing 10 (TS-02, DR-01, R-001, R-003, R-015, N-001, N-002, N-007, N-008, N-017). Evidence present, approval missing 1 (R-010). Open 3 (R-008, R-009, R-014). Later increment 9 (R-002, R-004, R-005, R-006, R-007, R-011, R-012, R-013, N-005).

### 3.1 Approved deferrals (DEC-37)

DEC-37.2 makes the deferral rule C: "A deferral needs an owner, reason, impact and replacement gate. A deferral is not automatic acceptance." Each deferral below moves foundation evidence to its replacement gate. The approved option of the finding does not change.

The owner of every deferral is David Tidey. Where the impact says "none", the reason is that there is no code path and there are no production users before the pilot.

| Finding | Deferred evidence | Reason | Impact | Replacement gate | Decision |
|---|---|---|---|---|---|
| TS-02 | Spike points 5, 8 and 10 run again with a pass, with the DEC-34 fixes. Export milestone 1 is approved on spike points 1-4, 6, 7 and 9 and on DEC-34 | Main has no export code | None before Increment 6 | Before Increment 6 | DEC-37.13 |
| R-001 | AT-100 (no client sequence). Spike points 4 and 7 are the outbox ordering evidence | AT-100 needs the live hub | None before Increment 2 | Increment 2 acceptance: the project-board and task-page part of AT-100 (packet 028). Increment 3 acceptance: the team board run (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 acceptance, AT-100" | DEC-37.13, DEC-45.15 |
| R-002 | AT-101 | The live board comes in Increment 2 | None before Increment 2 | AT-101 as written, with its project-link case: a later validation packet. It depends on the project-link packet (AC-15) and on the Increment 3 live team board (DEC-45 build-plan condition 3, David, PM-14 A, 2026-12-08). The project-link packet does not depend on team boards. The team-change case stays as additional coverage (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 acceptance, AT-101" | DEC-37.12, DEC-45.15 |
| R-004 | AT-103 | The RAG rating comes in Increment 4 | None before Increment 4 | Increment 4 acceptance, AT-103 | DEC-37.12 |
| R-005 | AT-104 and AT-92 | Manual card order comes in Increment 2 | None before Increment 2 | Increment 2 acceptance: the viewer and project-board parts of AT-92 (packet 028). Increment 3 acceptance: AT-104 and the team board part of AT-92 (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 acceptance, AT-104 and AT-92" | DEC-37.12, DEC-45.15 |
| R-006 | AT-78 | Exports come in Increment 6 | None before Increment 6 | Increment 6 acceptance. AT-78 must pass | DEC-37.12 |
| R-007 | AT-123 | Custom fields come in Increment 3 | None before Increment 3 | Increment 3 acceptance, AT-123 | DEC-37.12 |
| R-008 | AT-105 | There is no project-link endpoint before Increment 2 | None before Increment 2 | Increment 2 feature acceptance. AT-105 must pass | DEC-37.8 |
| R-009 | AT-106 | AT-106 needs the Increment 2 write endpoints. The packet 008 helper tests prove the mechanism | Low. There are no write endpoints before Increment 2, and every new write must use the protected-write helper | The AT-106 scenarios, each in the increment of its feature. The project-link move comes when its packet lands, before Increment 2 acceptance (DEC-47.1). The bulk team change comes in Increment 3, and the owner-only RAG change in Increment 4 (revised 2026-12-11, DEC-47.2). Superseded by DEC-47.2: "Increment 2 feature acceptance. AT-106 must pass" | DEC-37.9, DEC-47.2 |
| R-011 | AT-125 | Exports come in Increment 6 | None before Increment 6 | The resource budgets before Increment 6, and the supported maxima before the release (06 §2.1). AT-125 | DEC-37.12 |
| R-012 | AT-127 | Restore comes in Increment 7 | None before Increment 7 | Increment 7 acceptance, AT-127 | DEC-37.12 |
| R-013 | The process and staging evidence, and AT-30 | DEC-09 places this evidence before the pilot | None before the pilot | Before the pilot (DEC-09). AT-30 | DEC-37.12 |
| R-014 | AT-107 | Partial access loss needs live views and the purge control (Increment 2). The sign-out purge is already tested | None before Increment 2. Increment 1 browser data is project and team lists, fetched again for each request, with no live channel | Increment 2 feature acceptance: the Increment 2 part of AT-107 (packet 029). Increment 3 acceptance: the team board part. Increment 4 acceptance: the grant removal and the viewer project page part (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 feature acceptance. AT-107 must pass" | DEC-37.11, DEC-45.15 |
| R-015 | Point 10 run again on the render container | The render container is not built | None before Increment 6 | Before Increment 6 | DEC-37.13 |
| N-002 | The lock-order tests for board column and task rows, with AT-106 | Main has no column or task locks | None before Increment 2 | Increment 2 acceptance: the lock-order tests for column and task rows (packet 035). The AT-106 scenarios: in the increments of their features (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 acceptance, AT-106" | DEC-37.13, DEC-45.15 |
| N-005 | The AT-101 reconnect case | The live board comes in Increment 2 | None before Increment 2 | The AT-101 reconnect case, with AT-101 (the R-002 gate). In Increment 2, AT-65 and AT-90 show no replay after a reconnect (packet 029) (revised 2026-12-08, DEC-45.15). Superseded by DEC-45: "Increment 2 acceptance, the AT-101 reconnect case" | DEC-37.12, DEC-45.15 |
| N-007 | Point 8 (`test_obsolete_completion_then_newer_attempt_killed`) passes with the DEC-34.1 check. The backup options of OI-11 stay open | The DEC-34.1 check is not built | None before Increment 6 | Before Increment 6 | DEC-37.13 |
| N-008 | The same point 8 test, with the DEC-34.1 check | The DEC-34.1 check is not built | None before Increment 6 | Before Increment 6 | DEC-37.13 |
| N-017 | The AT-108 browser cases: two tabs, Back and Forward and an account switch. Note (2026-12-06, packet 015): `e2e/tests/back-after-sign-out.spec.ts` gives partial browser evidence for Back after sign-out (section 3, N-017 row). Two tabs, Forward and an account switch stay without browser evidence | These cases are not tested yet | None before Increment 2 | Increment 2 acceptance, AT-108. A Playwright packet can possibly cover it earlier | DEC-37.13 |

DEC-45.15 (07-decision-register, section 5.24) revises the replacement gates of R-001, R-002, R-005, R-014, N-005 and N-002. The Increment 2 parts stay at Increment 2 acceptance. The team board parts move to Increment 3. The AT-107 grant and project page parts move to Increment 4. The old gates are in "Superseded by DEC-45" notes.

DEC-47.2 (07-decision-register, section 5.26) revises the replacement gate of R-009. The split is the same as in the N-002 row of DEC-45.15. Each AT-106 scenario is due in the increment of its feature. The old gate is in a "Superseded by DEC-47.2" note.

DEC-37.9 also sets a rule for Increment 2 code packets: every protected write goes through the protected-write helper. An inventory test fails when a protected write does not use it (ARCHITECTURE.md, section 4.5).

## 4. GATE-I2.P checklist

GATE-I2.P (06-delivery-and-acceptance, section 2.1) has three C items:

| Item | Text (C) | Result | Evidence |
|---|---|---|---|
| 1 | An approved option for each High finding (GATE-I2, DEC-30.1). P: an explicit approved deferral in place of an option | Present | Each of the 31 findings has an approved option. The approver of every DEC is David Tidey (DEC-37.1). 12 findings are settled. For the other 19, a selected DEC or a C rule decides the fix, and DEC-37 approves a deferral of the evidence (section 3.1). DEC-37 gave four findings their C rule: R-008 (DEC-37.8), R-009 and R-014 (DEC-37.3) and R-010 (DEC-37.10). No finding uses the P part, a deferral in place of an option. Old result: "Missing". Old evidence: "8 findings are settled, with the approver \"To record\". 10 findings have a decision but no evidence. 4 findings have no C decision. One of them (R-010) has evidence. 9 findings need evidence from a later increment. No deferral is recorded" |
| 2 | An adopted Increment 2 default set (GATE-I2, DR-01). DEC-31.1 adopts it (DEC-01–DEC-14) | Present | 07-decision-register, section 4: every entry DEC-01–DEC-14 is "Selected (C) by DEC-31.1 (2026-12-02)". The approver is David Tidey, 2026-12-05 (DEC-37.1). The Rationale column holds the DR-01 rationale (DEC-37.6). Old text: "The approver is \"To record\". The DR-01 rationale is not recorded (section 3)" |
| 3 | Recorded foundation evidence for issuer/subject identity, direct-request non-disclosure and a second developer's clean-checkout sign-in (DEC-06, DEC-07, DEC-30.1) | Present | Issuer/subject identity: present (section 5.1). Direct-request non-disclosure: present for projects and teams (section 5.2). Clean-checkout sign-in by a second developer: present. The run of 2026-12-05 at `63c0353` is "Pass with deviations" (section 6.3). DEC-35 counts the run as the second developer's run. The requester chose option B (section 7, item 17). Packet 011 merged as `3f904a1`, and the re-run of step 6 as written passed (section 6.3). The approver accepts option B (DEC-37.7). Old text: "The approver is \"To record\" (section 7, items 17 and 18)" |

The sentence after the list applies to a deferral: "A deferral needs an owner, reason, impact and replacement gate. A deferral is not automatic acceptance." DEC-37.2 makes this sentence C. Each deferral in section 3.1 gives the four fields. The P part of item 1, a deferral in place of an option, stays P, and no finding relies on it. Old text: "No selected DEC adopts the deferral rule (GATE-I2.P item 1, P part)."

Result (2026-12-06, DEC-37): items 1, 2 and 3 are Present. GATE-I2.P therefore passes. GATE-I2.P names the items that are necessary to pass the gate. The 19 deferrals are not automatic acceptance (DEC-37.2). Their evidence is due at the replacement gates in section 3.1. This record does not record that Increment 2 begins.

## 5. Foundation evidence detail

### 5.1 TS-01: identity by issuer and subject

Requirement (07 §3): no email matching. Foundation tests cover issuer/subject identity, email change and reuse, and concurrent admission. Packet 007 built this part (`docs/specs/007-identity-sessions.md`, AC4 and AC5).

| Topic | Tests |
|---|---|
| Identity by issuer and subject | `api/tests/test_identity.py::test_first_sign_in_creates_viewer`, `api/tests/test_identity.py::test_same_subject_other_issuer_is_another_profile` |
| No email lookup path | `api/tests/test_identity.py::test_no_email_lookup_in_source`, `api/tests/test_identity.py::test_adversarial_email_lookup_detected` |
| Email change | `api/tests/test_identity.py::test_changed_email_keeps_one_profile`. One profile, the email changes, the role stays |
| Email reuse | `api/tests/test_identity.py::test_same_email_other_subject_is_another_profile`. A new subject with the email of a leaver gets a new Portfolio viewer profile, with no role transfer |
| Concurrent admission | `api/tests/test_identity.py::test_concurrent_first_sign_ins_make_one_profile` (8 transactions), `api/tests/test_identity.py::test_concurrent_callbacks_make_one_profile` (5 HTTP callbacks) |
| ID token checks before the claims are used | `api/tests/test_sign_in.py::test_callback_refuses_invalid_id_token` (16 cases, for example a wrong issuer, a trailing slash, an empty or long subject), `api/tests/test_sign_in.py::test_adversarial_explicit_checks_without_library_check` |
| Suspended profile | `api/tests/test_sign_in.py::test_suspended_user_refused_without_session`, `api/tests/test_sessions.py::test_suspended_user_refused_on_open_session` |
| No administrator by sign-in | `api/tests/test_operator.py::test_first_sign_in_without_admin_is_viewer`, `api/tests/test_operator.py::test_bootstrap_rerun_changes_nothing` |

DEC-37.4 makes AT-21 (issuer/subject identity) C in 03-access-control. The tests above cover its parts (test plan 007). Superseded by DEC-37: "03-access-control marks AT-21 (issuer/subject identity) P."

### 5.2 TS-03: policy module, selector contract, entry-point inventory, deny and non-disclosure cases

Requirement (07 §3): canonical policy module and selector contract, entry-point inventory and passing foundation deny and non-disclosure cases. Packets 008 and 009 built this part for projects and teams. Tasks, boards and reports come in later increments.

| Topic | Tests |
|---|---|
| Policy module: deny by default | `api/tests/test_authorize.py::test_unknown_action_denies`, `api/tests/test_authorize.py::test_missing_actor_denies`, `api/tests/test_authorize.py::test_suspended_actor_denied`, `api/tests/test_authorize.py::test_adversarial_wrong_record_type` |
| Policy module: role limits | `api/tests/test_authorize.py::test_viewer_owner_gets_no_write`, `api/tests/test_authorize.py::test_project_board`, `api/tests/test_authorize.py::test_team_board`, `api/tests/test_authorize.py::test_viewer_member_gets_no_other_team_action` |
| Selector contract: projects | `api/tests/test_project_selectors.py::test_fixture_visibility`, `api/tests/test_project_selectors.py::test_suspended_actor_sees_nothing`, `api/tests/test_project_selectors.py::test_missing_actor_sees_nothing`, `api/tests/test_project_selectors.py::test_adversarial_unfiltered_select_differs`, `api/tests/test_project_selectors.py::test_adversarial_membership_without_grant`, `api/tests/test_project_selectors.py::test_adversarial_retired_team_grant` |
| Selector contract: teams | `api/tests/test_team_selectors.py::test_visible_teams`, `api/tests/test_team_selectors.py::test_adversarial_viewer_member_of_retired_team`, `api/tests/test_team_selectors.py::test_missing_actor_sees_no_team` |
| Boundary enforcement (import-linter) | `api/tests/test_import_boundary.py::test_contracts_kept`, `api/tests/test_import_boundary.py::test_adversarial_forbidden_import_fails` (8 cases) |
| Entry-point inventory | `api/tests/test_route_protection.py::test_every_api_route_is_protected`, `api/tests/test_route_protection.py::test_adversarial_unprotected_route_detected`, `api/tests/test_viewer_team_exposure.py::test_route_inventory` (fails for a route that the test does not list) |
| Direct-request deny and non-disclosure: projects | `api/tests/test_projects_api.py::test_invisible_project_same_as_missing` (same status, body and headers as a missing project, 4 users), `api/tests/test_projects_api.py::test_adversarial_retired_team_grant_detail`, `api/tests/test_projects_api.py::test_routes_need_a_session` |
| Counts never include hidden records | `api/tests/test_projects_api.py::test_adversarial_total_before_pagination`, `api/tests/test_projects_api.py::test_adversarial_forged_cursor_stays_filtered`, `api/tests/test_teams_api.py::test_viewer_team_pagination` |
| Direct-request deny and non-disclosure: teams | `api/tests/test_teams_api.py::test_team_detail_access` (a retired team gives the same 404 as a missing team), `api/tests/test_viewer_team_exposure.py::test_viewer_route_walk`, `api/tests/test_viewer_team_exposure.py::test_viewer_guessed_team_routes` |
| Access changes apply at the next request | `api/tests/test_access_changes.py::test_removing_routes`, `api/tests/test_access_changes.py::test_downgrade_applies_next_request`, `api/tests/test_access_changes.py::test_suspension_applies_next_request`, `api/tests/test_retired_teams.py::test_retired_grant_absent_from_api` |
| Synthetic users through real Dex | `api/tests/test_dex_sign_in.py::test_sign_in_through_dex_as_each_role` (each user sees the fixture projects) |

### 5.3 DR-02: production refusal of development identity configuration

Requirement (07 §3): production refusal of development identity configuration. Packet 007 built this part (LOCAL-01 production start-up checks).

| Topic | Tests |
|---|---|
| Settings refuse development values in production | `api/tests/test_identity_settings.py::test_production_refuses` (21 cases, including `dev-mode`, `dev-issuer`, `dev-secret`, `localhost-issuer`, `localhost-callback` and `ca-file`) |
| Development values need the explicit development mode | `api/tests/test_identity_settings.py::test_development_values_need_development_mode` |
| The API does not start | `api/tests/test_identity_settings.py::test_create_app_refuses_development_mode_in_production`, `api/tests/test_identity_settings.py::test_create_app_refuses_missing_identity` |
| The refused values equal the Dex configuration | `api/tests/test_identity_settings.py::test_known_development_values_match_dex_config` |
| Operator commands refuse the Dex issuer in production | `api/tests/test_identity_settings.py::test_operator_settings_refuse_dev_issuer_in_production` |
| Compose: Dex only in `dev`, no development values in `prod` | `tests/test_compose_config.py::test_dex_only_in_dev`, `tests/test_compose_config.py::test_prod_api_identity_from_environment` |

### 5.4 Test run

| Field | Value |
|---|---|
| Date | 2026-12-04, 21:15 UTC |
| Commit | `e0fa8903d39a125465895f4b8afcfcbad51bee49` (main) |
| Environment | A private virtual environment in `/dev/shm` from `uv.lock`. Docker Engine 29.10.0 |
| Result | 423 tests collected, 423 passed, 0 failed, 0 skipped |

Command (one line in the run):

```bash
uv run pytest api/tests/test_identity.py api/tests/test_identity_settings.py \
  api/tests/test_sign_in.py api/tests/test_sessions.py api/tests/test_operator.py \
  api/tests/test_project_selectors.py api/tests/test_team_selectors.py \
  api/tests/test_authorize.py api/tests/test_projects_api.py api/tests/test_teams_api.py \
  api/tests/test_route_protection.py api/tests/test_import_boundary.py \
  api/tests/test_viewer_team_exposure.py api/tests/test_retired_teams.py \
  api/tests/test_access_changes.py api/tests/test_actor.py api/tests/test_protected_write.py \
  api/tests/test_dex_sign_in.py api/tests/test_me.py tests/test_compose_config.py \
  -q -p no:cacheprovider --basetemp=/dev/shm/gate
```

The base temporary folder `/dev/shm/gate` was deleted after the run.

What ran in Docker:

- PostgreSQL 17 in testcontainers: every test that uses the `world`, `app`, `browser`, `clean_identity` or `operator_env` fixtures. Examples are all of `test_identity.py` except the two source scans, and all of `test_projects_api.py`, `test_teams_api.py`, `test_project_selectors.py` and `test_protected_write.py`.
- The pinned Dex image: `api/tests/test_dex_sign_in.py`. This test also uses PostgreSQL 17.
- The `docker compose config` command, with no container: `tests/test_compose_config.py`.

What ran without Docker: `test_identity_settings.py`, `test_authorize.py`, `test_route_protection.py`, `test_import_boundary.py`, `test_viewer_team_exposure.py::test_route_inventory` and the two source scans in `test_identity.py`.

The Vitest files that section 3 names ran in `make test` for this packet. On the same code, `make test` gave 1268 pytest tests passed, 0 skipped, and 54 Vitest tests passed.

## 6. Clean-checkout sign-in (DR-02, GATE-I2.P item 3)

This is a manual demonstration. A second developer does it on the development database. That database has migrations 0001-0003 (2026-12-04). LOCAL-02 (ARCHITECTURE.md, section 12.8) requires it before Increment 2. AT-40 verifies the related handover outcome.

The steps come from `README.md`, sections "Local stack" and "Operator commands". The developer must not be the author of packets 007-009. DEC-35 (07-decision-register, section 5.14) decides that the 2026-12-05 run counts as the second developer's run. The rule about the author does not apply to this run.

### 6.1 Checklist

- [x] 1. Clean clone. Clone the repository into an empty folder. Check out the commit under test. Record its hash below.
- [x] 2. Prerequisites. Docker Engine with Compose v2, make and mkcert are installed. On Linux, `certutil` is installed too. On Debian and Ubuntu, run `sudo apt install make libnss3-tools`. (changed 2026-12-05 for the next run, packet 011)
  - Old text (the run of 2026-12-05): "Prerequisites. Docker Engine with Compose v2 and mkcert are installed."
  - Deviation 1 (2026-12-05): mkcert, libnss3-tools and make were not installed. The developer installed them. README "Prerequisites" lists mkcert only. It does not list make or libnss3-tools.
- [x] 3. Credentials file. `~/.config/pm-app/dev.env` exists with mode 600. It sets `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL` with personal, development-only credentials (OI-14). It also sets `PM_DATABASE_CA_FILE` to the absolute path of the database CA file. Both URLs add `sslrootcert` with the same absolute path. The CA file has mode 644. The two files are outside the repository. (changed 2026-12-05 for the next run, packet 011)
  - Old text (the run of 2026-12-05): "Credentials file. `~/.config/pm-app/dev.env` exists with mode 600. It sets `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL` with personal, development-only credentials (OI-14). The file is outside the repository."
- [x] 4. mkcert root. Run `mkcert -install`, then `make dev-certs`. The folder `.dev-certs/` holds `cert.pem`, `key.pem` and `rootCA.pem`.
- [ ] 4a. Optional, for a browser on another computer (the client). Do the steps of README "Browser on another computer" on the client. (added 2026-12-05 for the next run, packet 011)
  - Forward the port: `ssh -L 8443:127.0.0.1:8443 <user>@<stack-host>`.
  - Add only `.dev-certs/rootCA.pem` to the trust store of the client. Never copy `rootCA-key.pem`.
- [x] 5. Start the dev profile: `docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build`. Dex, `api-dev`, `web-dev` and `proxy-dev` start.
- [x] 6. Migrate: `docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate`. The development database has revisions 0001–0003 since 2026-12-04, so the step applies no revision.
  - Deviation 2 (2026-12-05): the command failed as written. psycopg reported that the root certificate file `/home/david/.config/pm-app/pvectpostgres-ca.crt` does not exist.
  - The database URL uses `sslmode=verify-full` with `sslrootcert=<host path>`. `deploy/compose/compose.yaml` mounts no database CA into `migrate`, `operator` or `api-dev`.
  - The developer used an override file outside the repository. It bind-mounts the CA file read-only at the same path into these three services. Then steps 5-9 passed. TLS verification stayed `verify-full`.
  - Re-run of step 6 (2026-12-05): the requester chose option B of section 7, item 17. Packet 011 merged as `3f904a1` (PR #34). Hermes, an automated Claude job, then re-ran step 6 as written.
    - A clean clone at `3f904a1` on the development host.
    - `~/.config/pm-app/dev.env` sets `PM_DATABASE_CA_FILE`. Both URLs use `sslmode=verify-full&sslrootcert=<the same absolute path>`. The CA file has mode 644.
    - The command was exactly as in step 6. There was no override file.
    - Result: exit 0. Alembic connected ("Context impl PostgresqlImpl") and applied no revision. The database is at revision 0003. TLS verification stayed `verify-full`.
    - Steps 1-5 and 7-9 were not re-run. Option B asks only for step 6.
- [x] 7. Seed: `docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm -e PM_ENVIRONMENT=development -e PM_OIDC_ISSUER=https://pm.localhost:8443/dex operator dev-seed`.
- [x] 8. For each synthetic user in section 6.2:
  - Open `https://pm.localhost:8443` and select "Sign in". Dex shows its login form.
  - Sign in with the email and the password from the README table "Synthetic users".
  - The page shows the name and the role.
  - In the same browser, open `https://pm.localhost:8443/api/v1/projects` and `https://pm.localhost:8443/api/v1/teams`. The lists agree with section 6.2.
  - Select "Sign out". The signed-out page shows.
  - Result (2026-12-05): all four synthetic users signed in through Dex. Each page showed the correct name and role. The two lists agreed with section 6.2. "Sign out" showed the signed-out page ("Signed out", "You are signed out of the service.").
  - Deviation 3 (2026-12-05): the browser ran on a separate client machine. It showed a certificate warning. The mkcert root ("mkcert david@pvectaidev") is trusted only on the development host, where `mkcert -install` ran. README assumes that the browser runs on the stack host.
- [x] 9. Stop: `docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev down`.

### 6.2 What each synthetic user sees

The values come from `README.md`, section "Access fixture".

| User | Role on the page | Projects in `GET /api/v1/projects` | Teams in `GET /api/v1/teams` |
|---|---|---|---|
| `admin` | Service administrator | Intranet refresh, Research pipeline, Finance review, Board pack, Private budget | Data, Legacy, Platform |
| `owner` | Contributor | Intranet refresh, Research pipeline, Private budget | Data, Platform |
| `contributor` | Contributor | Intranet refresh, Research pipeline | Data, Platform |
| `viewer` | Portfolio viewer | Intranet refresh, Finance review, Board pack | Data, Platform. Each item has only `id`, `name` and `retired` |

Note (2026-12-06, packet 015): the table lists only the access fixture of packet 008. Packet 012 adds the demo fixture (`README.md`, section "Demo slice"). `dev-seed` writes both fixtures. On a database with the demo fixture, the projects list also holds these projects:

- Every synthetic user sees Website relaunch, an organisation project.
- `admin`, `owner` and `contributor` also see Data warehouse, a restricted project with a grant for team Platform.
- The demo fixture adds no team, so the teams column does not change.

The run of 2026-12-05 in section 6.3 was at `63c0353`, before packet 012. Its results matched the table as it was at that time. The section 6.3 result does not change. The sign-in test of packet 015 (`e2e/tests/sign-in.spec.ts`) expects the table plus the demo projects.

### 6.3 Result

| Field | Value |
|---|---|
| Date | 2026-12-05 |
| Developer | David Tidey (DEC-35) |
| Commit | `63c0353` |
| Result | Pass with deviations |
| Notes | The stack ran on the development host. The browser ran on a separate client machine.<br>- Deviation 1 (step 2): make and libnss3-tools are not in README "Prerequisites". The developer installed mkcert, libnss3-tools and make.<br>- Deviation 2 (step 6): `run --rm migrate` failed as written, because Compose mounts no database CA. An override file outside the repository mounted the CA. TLS verification stayed `verify-full`.<br>- Deviation 3 (step 8): certificate warning on the client machine. The mkcert root is trusted only on the development host.<br>Packet 011 fixes deviations 1-3. It is not merged |
| Re-run of step 6 | 2026-12-05, commit `3f904a1` (packet 011, PR #34). Option B of section 7, item 17 |
| Re-run by | Hermes, an automated Claude job, on the development host |
| Re-run result | Pass. Step 6 ran as written, with no override file. Exit 0. No revision applied. TLS verification `verify-full`. Steps 1-5 and 7-9 were not re-run (section 6.1, step 6) |

## 7. Items for the approver

Items 1-13 are the findings with the status "Open", "Evidence present, approval missing" or "Later increment". For a deferral, the deferral rule needs four fields (06-delivery-and-acceptance, GATE-I2.P, P). This record gives no option that the documents do not contain.

Answered (2026-12-05 and 2026-12-06): David Tidey answered every item in a walk-through with Hermes. DEC-37 (07-decision-register, section 5.16) records the answers. Each item below names its DEC-37 part. The item text stays as it was.

1. R-008, project-link move authority and disclosure (Open).
   - Decision needed: approve the P rules of 03-access-control, section 2.1, or record a deferral.
   - Options in the documents: the triage fix in `openai-review-triage.md`, section A ("A project-link move needs read access to the task ... Show what becomes visible before the move"). The requester accepted it (07, section 8.5). It is P in 03 §2.1.
   - Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.8): "Approve and defer as proposed." The 03 §2.1 rules are C. Deferral: owner David Tidey, reason no project-link endpoint before Increment 2, impact none before Increment 2, replacement gate Increment 2 feature acceptance (AT-105).
2. R-009, write authority under concurrent policy change (Open).
   - Decision needed: confirm the DEC-31.4 scope note for AC-28 (refer to item 14), or record a deferral. AT-106 (P) needs the Increment 2 write endpoints.
   - Options in the documents: AC-28 and 03-access-control, section 2.8, as written. The due gate in 06 §2.2 is "before Increment 2 begins".
   - Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.9): "Happy to take your recommendations". AC-28 is C (DEC-37.3). Deferral: owner David Tidey, replacement gate Increment 2 feature acceptance (AT-106). Every protected write goes through the protected-write helper, with an inventory test. DEC-47.2 splits the R-009 gate. Each AT-106 scenario is due in the increment of its feature (section 3.1) (revised 2026-12-11, DEC-47.2).
3. R-010, oldest-transaction gate (Evidence present, approval missing).
   - Decision needed: approve the outbox ordering design, or record a deferral.
   - Options in the documents: ARCHITECTURE.md, section 6.2, "Ordering without a global gate (P)", which applies the accepted triage fix. ADR-0008 validation 7 is its evidence. The spike record gives Pass for validations 4 and 7.
   - The outbox lock wait under a burst is above the 50 ms review value of ARCHITECTURE.md, section 6.2. The approver decides whether it needs action (spike record, follow-up 8).
   - Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.10): "Take recommendation". ARCHITECTURE.md, section 6.2, is C. The burst lock wait is a stress case, not a breach. A new check measures the lock wait again at the FIX-02 workload. The 50 ms value stays P.
4. R-014, client purge after partial access loss (Open).
   - Decision needed: confirm the DEC-31.4 scope note for AC-29 (refer to item 14), or record a deferral.
   - Options in the documents: AC-29 and 03-access-control, section 2.9, as written. The due gate in 06 §2.2 is "before Increment 2 begins".
   - Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.11): "Happy with your recommendation". AC-29 is C (DEC-37.3). Deferral: owner David Tidey, replacement gate Increment 2 feature acceptance (AT-107).
5. R-002, removal events (Later increment, Increment 2). Decision needed: a deferral to AT-101 in Increment 2. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
6. R-004, RAG history audience (Later increment, Increment 4). Decision needed: a deferral to AT-103 in Increment 4. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
7. R-005, rank values in live events (Later increment, Increment 2). Decision needed: a deferral to AT-104 and AT-92 in Increment 2. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
8. R-006, export invalidation (Later increment, Increment 6). Decision needed: a deferral to AT-78 in Increment 6. The D-06 part of AC-25 rule 20 stays P. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
9. R-007, custom values after a project move (Later increment, Increment 3). Decision needed: a deferral to AT-123 in Increment 3. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
10. R-011, export capacity (Later increment, Increment 6). Decision needed: a deferral to AT-125. The C export milestones of 06 §2.1 already name the due gates: budgets before Increment 6, supported maxima before release. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
11. R-012, restore reconciliation (Later increment, Increment 7). Decision needed: a deferral to AT-127 in Increment 7. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
12. R-013, Okta leaver automation (Later increment, Increment 7). Decision needed: a deferral of the manual-process evidence to the pilot (DEC-09: "Process and staging evidence before pilot") and AT-30. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.
13. N-005, resume and the delivered set (Later increment, Increment 2). Decision needed: a deferral to the AT-101 reconnect case in Increment 2. Deferral fields: owner To record. Reason To record. Impact To record. Replacement gate To record.
   - Answered (2026-12-05, DEC-37.12): "I approve all 9". Owner David Tidey. Section 3.1 gives the reason, impact and replacement gate.

These approver questions were open. They are answered (2026-12-05 and 2026-12-06, refer to each item). Old text: "The open approver questions stay open as they are:"

14. The DEC-31.4 scope note (07-decision-register, section 5.10). The approver must confirm the extra IDs LIF-03, D-06, CF-16, CF-17, RCF-07, EX-02, RP-09, AC-28, AC-29, OPS-03, OPS-04 and the live-update metric in 04. Their P parts stay P until then.
    - Answered (2026-12-05, DEC-37.3): "A." The approver confirms the whole scope note. The P parts that waited for it are C. A part whose own source rule is P stays P.
15. The tests outside the DEC-31.4 named scope, for example AT-70–AT-90 and the P tests AT-16, AT-21, AT-22 and AT-24. 03-access-control, section 5.3, says: "The approver decides the adoption of AT-70–AT-90."
    - Answered (2026-12-05, DEC-37.4): "Adopt them all". A test part is C only if its source rule is C.
16. The four ARCHITECTURE.md C bullets that name implementation details.
    - Answered (2026-12-05, DEC-37.5): "A". The behaviour stays C. The literal detail is P, with a "Superseded by DEC-37" note.
17. GATE-I2.P item 3: the clean-checkout sign-in by a second developer (section 6.3). DEC-35 counts the 2026-12-05 run as the second developer's run. The result is "Pass with deviations". Step 6 passed only with a database CA override outside the repository.
   - Decision needed: does the run close GATE-I2.P item 3 and the DR-02 manual demonstration?
   - Option A: the run closes the item now.
   - Option B: the item closes after packet 011 merges, with a re-run of step 6 as written.
   - Option C: the item closes after packet 011 merges, with no re-run.
   - Chosen (2026-12-05): the requester chose option B. Packet 011 merged as `3f904a1` (PR #34). The re-run of step 6 as written passed on 2026-12-05 (section 6.1, step 6, and section 6.3).
   - Status: by the rules of section 2.2, DR-02 is "Settled: decision and evidence present" (section 3). Section 4, item 3, is "Present". Old text: "Until the approver decides, DR-02 stays \"Decision present, evidence missing\" (section 3)."
   - Still open: does the approver accept the choice of the requester? Item 18 asks the same question for every DEC.
   - Still open: option B does not name the person who re-runs step 6. Hermes, an automated Claude job, ran it on the development host.
   - Also open: do later runs need a different person? DEC-35 decides only the 2026-12-05 run.
   - Answered (2026-12-05, DEC-37.1, DEC-37.7): the approver accepts option B and the re-run of step 6 by Hermes. Later runs: not decided.
   - Old text: "GATE-I2.P item 3: the clean-checkout sign-in record in section 6.3 is \"To record\"."
18. The approver name: every DEC entry has the approver "To record" (07-decision-register, section 1). Decide whether a requester selection meets "an approved option" in GATE-I2.P item 1, or record the approver for each DEC. This includes DEC-35: decide whether the approver accepts the decision of the requester that the 2026-12-05 run counts.
    - Answered (2026-12-05, DEC-37.1): "A. I hold all four roles." The approver of DEC-01–DEC-35 is David Tidey, on 2026-12-05. The approver of DEC-36 is David Tidey, on 2026-12-06.
19. DR-01, the rationale of the default register (Decision present, evidence missing).
   - Decision needed: record the rationale for DEC-01–DEC-14.
   - Source: 07-decision-register, section 4 (P), requires "selected option and rationale as separate fields". Section 3 (DR-01) requires the rationale.
   - Answered (2026-12-05, DEC-37.6): "Approve as drafted". 07-decision-register, section 4, has a Rationale column. DR-01 is Settled.
20. DEC-36, the demo slice before GATE-I2 (07-decision-register, section 5.15). The demo slice can be built and merged to main before GATE-I2 passes. GATE-I2 and GATE-I2.P still apply to every other part of Increment 2. DEC-36 changes no status in this record.
   - Not decided: do the demo slice packets count as Increment 2 delivery when GATE-I2 passes?
   - Not decided: any change to a High finding or to its status.
   - The approver is "To record", as for DEC-01–DEC-35. Refer to item 18.
   - Answered (2026-12-06, DEC-37.16): "Yes to all three". The approver of DEC-36 is David Tidey. Packets 012 and 013 count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass. The 06 §2.1 display-ID sentence is corrected.

## 8. Follow-ups

This record changes no requirement, marker, decision or test. These stale or inconsistent statements are for a later packet. DEC-37 closes items 6 and part of item 4 (2026-12-06). The line numbers refer to the files after this change.

1. `docs/requirements/07-decision-register.md:732`, `:734` and `:752` give the review files as `work/openai-*.md`. The files are in `docs/reviews/`. The same old paths are in these places, which are possibly history:
   - `docs/requirements/07-decision-register.md:791` and `:792` (revision ledger)
   - `docs/requirements/00-overview.md:19` and `:21`
   - `docs/ARCHITECTURE.md:1512` and `:1538` (change log).
2. Done in part (2026-12-05, DEC-35). `docs/requirements/06-delivery-and-acceptance.md:22` now gives the range DEC-01–DEC-35. It still gives the open items as OI-01–OI-08. The register holds OI-01–OI-15. Old text: "`docs/requirements/06-delivery-and-acceptance.md:22` says \"Decisions DEC-01–DEC-26 and open items OI-01–OI-08 are in 07-decision-register\". The register now holds DEC-01–DEC-32 and OI-01–OI-14."
3. `docs/specs/009-viewer-team-read.md:13`, `:31` and `:32` say "to be recorded as DEC-32". 07-decision-register, section 5.11, now records DEC-32.
4. Done in part (2026-12-06, DEC-37.7). The DR-02 row of 07-decision-register, section 8.4, now starts with the outcome "Settled". TS-01 and TS-03 keep "Engineering gate". Old text: "`docs/requirements/07-decision-register.md:700`, `:702` and `:719` keep the disposition "Engineering gate" for TS-01, TS-03 and DR-02. Packets 007-009 now give part of the evidence. Section 8 is history under the outcome note at line 658, so a change is possibly not necessary."
5. Done in part (2026-12-05). `docs/reviews/adr-0008-spike.md` (commit `27233e7`) records the spike results. Points 1-4, 6, 7 and 9 Pass. Point 5 is Partial. Points 8 and 10 Fail. ADR-0008 has a "Validation result" section that points to the record. DEC-34 answers points 8 and 10, but its fixes are not built. ADR-0008 stays Proposed. The approver decides its status (spike record, follow-up 1). DEC-37 does not decide it. Old text: "`docs/adr/0008-job-queue.md:123` names a validation spike before GATE-I2. Main holds no result of the spike. TS-02, R-010, R-015, N-007 and N-008 depend on it."
6. Done (2026-12-06, DEC-37.6). 07-decision-register, section 4, has a Rationale column for DEC-01–DEC-14. Old text: "`docs/requirements/07-decision-register.md:67` (section 3, DR-01) requires a register "with IDs, authority, rationale and decision dates". `:80` (section 4, P) and `:49` (section 2, P) require the rationale as a recorded field. The section 4 table at `:88`–`:101` has no rationale field for DEC-01–DEC-14."
7. Done (2026-12-05, packet 011, PR #34, commit `3f904a1`). README "Prerequisites" lists `make` and, on Linux, `certutil` (`libnss3-tools`). Section 6.1, step 2, names them for the next run. Old text: "README \"Prerequisites\" lists mkcert only. It does not list make or libnss3-tools (section 6.1, deviation 1). Packet 011 plans the fix."
8. Done (2026-12-05, packet 011, PR #34, commit `3f904a1`). `deploy/compose/compose.yaml` mounts the database CA file from `PM_DATABASE_CA_FILE` read-only into `api`, `api-dev`, `migrate` and `operator`, at the same path as on the host. The re-run of step 6 as written passed (section 6.3). Old text: "`deploy/compose/compose.yaml` mounts no database CA into `migrate`, `operator` or `api-dev`. With `sslmode=verify-full` and a host path in `sslrootcert`, `run --rm migrate` fails (section 6.1, deviation 2). Packet 011 plans the fix."
9. Done (2026-12-05, packet 011, PR #34, commit `3f904a1`). README "Browser on another computer" gives the SSH port forward and the trust store steps for the client. Section 6.1, step 4a, names it for the next run. Old text: "README has no trust step for a browser on a separate client machine. The mkcert root is trusted only on the stack host (section 6.1, deviation 3). Packet 011 plans the fix."
10. Open (added 2026-12-06, packet 015). The packet 015 spec, section "Follow-ups", names work that is not built. Open item OI-16 holds the matching questions:
    - a CI job for `make e2e-dev`
    - Dependabot for the npm package in `e2e/`, with the matching file list in the Dependabot exception of `.github/scripts/validate_pr.py` and `AGENTS.md`
    - possibly, Playwright tests for two tabs, Forward and an account switch (AT-108, the N-017 deferral in section 3.1).

## 9. Change notes

| Date | Change |
|---|---|
| 2026-12-05 | ADR-0008 spike results (`docs/reviews/adr-0008-spike.md`, commit `27233e7`) and DEC-34. Section 2.3: the approver fact names DEC-01–DEC-34, and a new fact names the spike commit. Section 3: TS-02, R-015, N-007 and N-008 cite the spike tests and stay "Decision present, evidence missing". Their spike points are Fail or Partial, and the DEC-34 fixes are not built. R-010 changes from "Open: needs an option or an approved deferral" to "Evidence present, approval missing", because validations 4 and 7 pass and no C rule decides the ordering design. The old evidence of the five rows was "None. ADR-0008 validation N has no recorded result". Counts, section 4 item 1, section 7 item 3 and section 8 item 5 follow |
| 2026-12-05 | DEC-35 and the clean-checkout sign-in of 2026-12-05 at commit `63c0353`. Section 2.3: the approver fact names DEC-01–DEC-35. Section 6: DEC-35 sentence after the author rule, which stays. Section 6.1: steps 1-9 ticked, with notes for deviations 1-3 and the step 8 result. Section 6.3: "Pass with deviations". Section 3, DR-02: the evidence and decision columns name the run and DEC-35. The status stays "Decision present, evidence missing", because the approver decides whether the run closes the evidence. The old evidence was "Manual demonstration by a second developer: not recorded (section 6)". Section 4, item 3: the result changes from "Missing (one of three parts)" to "Recorded. Closure open". Section 7, items 17 and 18, and section 8, items 2, 7, 8 and 9 follow. Counts unchanged |
| 2026-12-05 | DEC-36 and option B of section 7, item 17. Section 1: a DEC-36 note. Section 2.3: the approver fact names DEC-01–DEC-36. Section 6.1: steps 2 and 3 changed for the next run, with the old text kept. New optional step 4a. A note for the re-run of step 6 at `3f904a1`. The results of the 2026-12-05 run do not change. Section 6.3: three rows for the re-run. Section 3, DR-02: the status changes from "Decision present, evidence missing" to "Settled: decision and evidence present". The reason: the requester chose option B, packet 011 merged and the re-run of step 6 as written passed. The old evidence ended "Packet 011 fixes the deviations and is not merged. The approver decides whether the run closes the evidence (section 7, item 17). Real-Okta test: Increment 7". Counts follow. Section 4: item 1 counts follow. Item 3 changes from "Recorded. Closure open (section 7, item 17)" to "Present". Section 7: item 17 records the choice and the questions that stay open. New item 20 for DEC-36. Section 8: items 7-9 are done by packet 011. DEC-36 changes no status |
| 2026-12-06 | DEC-37, the approver answers of 2026-12-05 and 2026-12-06, and the packet 014 result (`docs/reviews/check-before-send-spike.md`). Header: status and approver. Section 1: the DEC-37 sentence, with the old text kept. Sections 2.1-2.3: DEC-37 as a source, a note on deferrals, the approver fact and the packet 014 fact. Section 3: each row cites its DEC-37 part. R-003, R-010 and N-001 change to "Settled: decision and evidence present". DR-01 changes to Settled (rationale, DEC-37.6). R-008, R-009 and R-014 change from "Open" to "Later increment". R-001 changes from "Decision present, evidence missing" to "Later increment", because spike points 4 and 7 are its pre-gate evidence (DEC-37.13). TS-02, R-015, N-002, N-007, N-008 and N-017 keep "Decision present, evidence missing", because a deferral alone changes no status. 19 rows have an approved deferral. New section 3.1 lists the deferrals. Counts follow. Each changed status has an "Old status" note. Section 4: item 1 changes from "Missing" to "Present". GATE-I2.P passes. Section 7: each item is answered. Section 8: item 6 is done, and item 4 is done in part |
| 2026-12-06 | Packet 015 (PR #43, merge commit `ed06be1`), the browser smoke test. Section 3, N-017: the evidence column cites `e2e/tests/back-after-sign-out.spec.ts` as partial browser evidence for Back after sign-out, with its limit. The old text is kept. The status stays "Decision present, evidence missing", and the deferral stays (DEC-37.13, AT-108). Section 3.1: the N-017 row notes the partial browser evidence. Section 6.2: a note on the demo projects of packet 012. The section 6.3 result does not change. Section 8: new item 10 for the open packet 015 follow-ups. Counts unchanged |
| 2026-12-08 | DEC-45.15, the revised replacement gates (07-decision-register, section 5.24). Section 3.1: the replacement gate and decision columns of R-001, R-002, R-005, R-014, N-005 and N-002, and a DEC-45 paragraph after the table. The R-002 gate follows build-plan condition 3 (David, PM-14 A, 2026-12-08): a later validation packet runs the AT-101 project-link case. The status of each finding in section 3 does not change. The old gates are kept in "Superseded by DEC-45" notes. Counts unchanged |
| 2026-12-11 | DEC-47.2, the revised R-009 replacement gate (07-decision-register, section 5.26). Section 3.1: the replacement gate and decision columns of R-009, and a DEC-47 paragraph after the table. The project-link move scenario comes with its packet, before Increment 2 acceptance (DEC-47.1). The status of R-009 in section 3 does not change. Section 3, R-009 row, and section 7, item 2: a pointer to the revised gate. A "Superseded by DEC-47.2" note keeps the old gate. Counts unchanged |
