# Delivery and Acceptance

| | |
|---|---|
| **Document** | 06-delivery-and-acceptance.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.6 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Development lead |

## 1. About this document

This document defines how the first release is delivered and how it is accepted. It contains:

- the Increment 2 decision gate (GATE-I2) and the seven increments (revised 2026-12-04, DEC-31) Superseded by DEC-31: "the seven proposed increments".
- the first usable slice
- development and handover requirements (DEV-01–DEV-04)
- fixtures and test handover (FIX-01–FIX-03, TEST-01, DOC-01)
- every acceptance test that is not an access test (AT-01–AT-13, AT-25–AT-37, AT-40, AT-42, AT-44–AT-69, AT-93–AT-99, AT-120–AT-145) (revised 2026-12-02, R-044) (revised 2026-12-25, DEC-55) Superseded by DEC-55: "AT-120–AT-139"
- an index of all acceptance tests, including the access tests that live in 03-access-control.

The requirement-status legend (C confirmed, P proposed, O open) is in 00-overview. Decisions DEC-01–DEC-62 and open items OI-01–OI-08 are in 07-decision-register. OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08 are closed by DEC-20–DEC-26. (revised 2026-12-02, DEC-20–DEC-26) (revised 2026-12-05, DEC-35) Superseded by DEC-35: "Decisions DEC-01–DEC-26" (revised 2026-12-05, DEC-36) Superseded by DEC-36: "Decisions DEC-01–DEC-35" (revised 2026-12-06, DEC-37) Superseded by DEC-37: "Decisions DEC-01–DEC-36" (revised 2026-12-06, DEC-38) Superseded by DEC-38: "Decisions DEC-01–DEC-37" (revised 2026-12-06, DEC-39) Superseded by DEC-39: "Decisions DEC-01–DEC-38" (revised 2026-12-07, DEC-40) Superseded by DEC-40: "Decisions DEC-01–DEC-39" (revised 2026-12-07, DEC-41) Superseded by DEC-41: "Decisions DEC-01–DEC-40" (revised 2026-12-07, DEC-42) (revised 2026-12-07, DEC-43) Superseded by DEC-42 and DEC-43: "Decisions DEC-01–DEC-41" (revised 2026-12-08, DEC-44) Superseded by DEC-44: "Decisions DEC-01–DEC-43" (revised 2026-12-08, DEC-45) Superseded by DEC-45: "Decisions DEC-01–DEC-44" (revised 2026-12-09, DEC-46) Superseded by DEC-46: "Decisions DEC-01–DEC-45" (revised 2026-12-11, DEC-47) Superseded by DEC-47: "Decisions DEC-01–DEC-46" (revised 2026-12-20, DEC-52) Superseded by DEC-52: "Decisions DEC-01–DEC-47" (revised 2026-12-25, DEC-55) Superseded by DEC-55: "Decisions DEC-01–DEC-52" (revised 2026-12-26, DEC-56) Superseded by DEC-56: "Decisions DEC-01–DEC-55" (revised 2026-12-26, DEC-57) Superseded by DEC-57: "Decisions DEC-01–DEC-56" (revised 2026-12-26, DEC-58) Superseded by DEC-58: "Decisions DEC-01–DEC-57" (revised 2026-12-26, DEC-59) Superseded by DEC-59: "Decisions DEC-01–DEC-58" (revised 2026-12-28, DEC-60) Superseded by DEC-60: "Decisions DEC-01–DEC-59" (revised 2026-12-29, DEC-61) Superseded by DEC-61: "Decisions DEC-01–DEC-60" (revised 2026-12-29, DEC-62) Superseded by DEC-62: "Decisions DEC-01–DEC-61"

Decisions DEC-27 and DEC-28 and accepted risk AR-01 are also in 07-decision-register. Version 0.3 applies the independent review of 2 December 2026. Each change is marked with its finding number (R-nnn). (revised 2026-12-02, DEC-28)

Version 0.4 applies the re-check of the independent review and DEC-29. Each change is marked with its finding number (N-nnn or R-nnn). Open items OI-09 and OI-10 are in 07-decision-register. (added 2026-12-02, DEC-29) The architecture is ARCHITECTURE.md (document number 05).

Version 0.5 applies DEC-30 (07-decision-register). DEC-30 closes OI-09 and OI-10. (added 2026-12-02, DEC-30)

- DEC-30.1: the High findings of the independent review and its re-check join GATE-I2 (section 2.1).
- DEC-30.2: PostgreSQL `LISTEN/NOTIFY` is the fan-out of live events. The tests and steps for the separate live-event service are superseded.

Version 0.6 records DEC-31 (07-decision-register). DEC-31.5 moves development and production to an existing, centrally managed PostgreSQL 17 instance. DEC-31.3 does not adopt the OPS-02 automation option, so AT-135 is not adopted. Separate packets change the C / P markers that DEC-31.2 and DEC-31.4 approve, one document at a time. (added 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "A separate packet changes the C / P markers that DEC-31.2 and DEC-31.4 approve."

DEC-31 marker part 6 applies the markers of DEC-31.2 and DEC-31.4 to this document (refer to 07-decision-register, section 5.10, marker progress). The changes are: (added 2026-12-04, DEC-31)

- DEC-14 adopts the seven-increment plan, TEST-01, FIX-01–FIX-03 and DOC-01. These are C, except the parts marked P.
- DEC-31.4 names the tests AT-93–AT-99 and AT-120–AT-139 in this document. They are C, except the test parts whose source rule is P. AT-135 is not adopted (DEC-31.3).
- Parts that depend on a scope-note ID of DEC-31.4 stay P until the approver confirms the scope. C (DEC-37.3): The approver confirmed the scope. These parts are now C, except the parts that stay P for another reason. (added 2026-12-06, DEC-37)
- A test or bullet outside the named scope is C where a selected DEC or a C rule decides it directly. The other parts keep their markers.

All acceptance tests in this document describe future verification. Up to the date of this document, no test ran on an application. Every application case has the execution state **Not run** (see TEST-01).

## 2. Implementation sequence and decision gate

DEC-14 adopts the seven-increment plan (07-decision-register, DEC-31.1). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the heading was "2. Proposed implementation sequence and decision gate".

### 2.1 Increment 2 gate

**GATE-I2  C.** Settle these High review findings before Increment 2 begins: (revised 2026-12-02, DEC-30)

- the ten original High findings (07-decision-register, section 3)
- the High findings of the independent review, R-001–R-015 (DEC-30.1)
- the High findings of its re-check, N-001, N-002, N-005, N-007, N-008 and N-017 (DEC-30.1).

Each finding that DEC-30.1 adds closes with its document fix and the matching foundation evidence (a test result or spike evidence). (added 2026-12-02, DEC-30)

Superseded by DEC-30: "Settle all ten High review findings before Increment 2 begins."

C (GATE-I2, DEC-08, DEC-14, DEC-18): 07-decision-register (High findings) defines decision/evidence requirements. Report architecture is agreed early. Full report templates and outputs are delivered in later increments. All seven increments belong to the first release. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "the proposed first release".

The v1.11 decision-register wording of the same gate is also retained: "All ten High findings must be settled before Increment 2. The new proposals below have no recorded approval yet; application checks are planned and have not been run."

DEC-31.1 selected these proposals (DEC-01–DEC-14) on 2026-12-02. The quotation is history only. (added 2026-12-04, DEC-31)

Note (C, DEC-36): the demo slice can be built and merged to main before GATE-I2 passes. The demo slice is the first usable slice of section 2.4 without its live part. GATE-I2 and GATE-I2.P do not change. They apply to every other part of Increment 2. The demo slice code obeys every C rule that applies to it (07-decision-register, DEC-36). For example, it records task activity (ACT-01, KX-08) and places cards under KX-04. (added 2026-12-05, DEC-36)

Note (C, DEC-37.16): packets 012 and 013 (the demo slice) count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass. (added 2026-12-06, DEC-37)

Note (C, DEC-57.5): David Tidey accepted Increment 2 on 2026-12-26 under "Feature acceptance" (TEST-01). So packets 012 and 013 now count as Increment 2 delivery (DEC-37.16). The deferrals of the close-out are AT-137.12 (DEC-54.1) and the Firefox and Safari part of AT-136.11 (DEC-57.2). Each deferral keeps its replacement gate open. A deferral is not automatic acceptance (DEC-37.2). (added 2026-12-26, DEC-57)

Note (C, DEC-59.1, DEC-59.2): The deferred part of AT-136.11 covers every browser that 04-non-functional-and-operations, section 6.2, names other than Chromium. These browsers are Firefox, Firefox ESR, Safari, mobile Safari and mobile Chrome (DEC-59.1). The five open deferrals in `docs/reviews/increment-2-acceptance.md`, section 12, are the full set of open deferrals at Increment 2 acceptance (DEC-59.2). (added 2026-12-26, DEC-59)

**GATE-I2.P  C / P.** To pass the gate, these items are necessary: (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

- C (GATE-I2, DEC-30.1): an approved option for each High finding. P: an explicit approved deferral in place of an option. No selected DEC adopts the deferral. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "an approved option or explicit approved deferral for each High finding".
- C (GATE-I2, DR-01): an adopted Increment 2 default set. DEC-31.1 adopts it (DEC-01–DEC-14). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-06, DEC-07, DEC-30.1): recorded foundation evidence for issuer/subject identity, direct-request non-disclosure and a second developer's clean-checkout sign-in. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DEC-37.2): A deferral needs an owner, reason, impact and replacement gate. A deferral is not automatic acceptance. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

The evidence record for the High findings that GATE-I2 names is in `docs/reviews/gate-i2-evidence.md`. (added 2026-12-04, GATE-I2 record)

Note (added 2026-12-02, DEC-29): DEC-30.1 closes open item OI-09. The High findings of the independent review and its re-check join GATE-I2 (section 2.1, 07-decision-register). (revised 2026-12-02, DEC-30) Superseded by DEC-30: "open item OI-09 asks whether the High findings of the independent review and its re-check also join GATE-I2 (see 07-decision-register)." DEC-29 closes the external document review. The remaining implementation-detail items are tracked engineering items for the foundation spike and the acceptance tests (see ARCHITECTURE.md, "Engineering items for the foundation spike"). Their evidence is recorded with the foundation proof or with the tests that cover them.

Milestones (C / P). The gate and the increments use three separate milestones. (added 2026-12-02, R-044) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

- **Decision approval.** P: The rules that an increment implements are approved before that increment begins (section 2.2). An approval is not evidence that a feature works. No selected DEC adopts this general rule. 07-decision-register, section 2, keeps the related prerequisite rule P. The due gates of the selected decisions are in section 2.2. (revised 2026-12-04, DEC-31)
- **Foundation proof.** C (DEC-06, DEC-07, DEC-30.1): The GATE-I2.P foundation evidence from Increment 1 (identity, direct-request non-disclosure and the clean-checkout sign-in) is recorded before Increment 2 begins. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- **Feature acceptance.** C (TEST-01, DEC-14): An increment is accepted when every atomic child case mapped to it passes (TEST-01). A parent test passes only when all its child cases pass. The index in section 5.2 shows the increment for each part. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

The increment sequence in section 2.3 is the delivery plan. The build order in ARCHITECTURE.md agrees with it. For example, manual reorder is delivered in Increment 2, after GATE-I2. Packet 012 delivers display IDs before the gate, under DEC-36 (the demo slice). (added 2026-12-02, R-044) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "For example, manual reorder and display IDs are delivered in Increment 2, after GATE-I2."

The clean-checkout sign-in evidence is the demonstration that LOCAL-02 requires before Increment 2 (see ARCHITECTURE.md, LOCAL-01 and LOCAL-02). AT-40 verifies the related handover outcome.

C (DEC-08, DEC-31.1): Exports use three milestones. (revised 2026-12-02, N-019) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

1. **Design feasibility, before Increment 2 begins.** Approve the export topology, limit strategy and failure boundaries with early feasibility evidence. Feasibility evidence is not a production budget.
2. **Resource budgets, before Increment 6 begins.** Approve the numeric resource budgets for export generation (JOB-02, see ARCHITECTURE.md).
3. **Supported maxima, before the release.** Set the supported maximum for each report and mode from the Increment 6 load tests (02-reporting, EX-02, DEC-28, and AT-125). Prove full export capacity and recovery before the Increment 6 release.

P: Later production inputs can remain Open with owners and due gates. A recommendation copied into this document does not close a finding. (revised 2026-12-02, R-055, R-011, DEC-28)

> Superseded: "Approve export topology, limit strategy and failure boundaries with representative feasibility evidence before Increment 2. Approve numeric resource budgets before Increment 6 and prove full capacity/recovery before its release."

### 2.2 Decision prerequisites for the new scope

Decisions DEC-15–DEC-18 are confirmed (C). C (DEC-31.4): DEC-31.4 closed OI-05 on 2026-12-02. It approves their detail rules in its named scope, and the due gates that follow. The parts that stay P are in 07-decision-register, section 5.10. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Their detail rules are proposals (P) and need approval under OI-05 (see 07-decision-register). The due gates that follow are proposals."

- C (DEC-31.4): The real-time rules RT-02–RT-07 (01-work-management) and AC-27 (03-access-control) must have approval before Increment 2 begins. DEC-31.4 gives this approval, except the parts that 07-decision-register, section 5.10, lists. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-09, DEC-31.1): The session policy under DEC-09 (idle and absolute limits and the SES-01 idle tolerance in 04-non-functional-and-operations) must have approval before the Increment 1 session build begins. DEC-31.1 gives this approval (DEC-09). (added 2026-12-02, N-012) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (live-update metric, DEC-37.3): The live update delivery target (04-non-functional-and-operations) must have approval before Increment 2 begins, because AT-130 first applies there. The DEC-17 part of that row is C. (added 2026-12-02, N-012) (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric, a scope-note item of DEC-31.4)".
- C (DEC-31.4): The configurable-field rules CF-04–CF-14 (01-work-management) and AC-23–AC-26 (03-access-control) must have approval before Increment 3 begins. DEC-31.4 gives this approval, except the parts that 07-decision-register, section 5.10, lists. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-31.4): The field-reporting rules RCF-01–RCF-06 (02-reporting) must have approval before Increment 5 begins. DEC-31.4 gives this approval, except the parts that 07-decision-register, section 5.10, lists. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-22, DEC-31.4): RCF-06 also needs the answer to OI-02 before Increment 5 begins. Closed 2026-12-02: DEC-22 answers OI-02, and RCF-06 is revised in 02-reporting. (revised 2026-12-02, DEC-22) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Decisions DEC-20–DEC-26 are confirmed (C). C (DEC-31.4): OI-05 also covered PR-05, KX-10, KX-11, CF-15, M-09 and AT-91–AT-99. DEC-31.4 closed OI-05. It approves these rules and tests, and the due gates that follow. The test parts that stay P are in 07-decision-register, section 5.10. (added 2026-12-02, DEC-20–DEC-26) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Their detail rules are proposals (P). OI-05 now also covers PR-05, KX-10, KX-11, CF-15, M-09 and AT-91–AT-99. The due gates that follow are proposals."

- C (DEC-04, DEC-31.1, DEC-31.4): The manual order and board sort rules KX-04 (revised), KX-10 and KX-11 (01-work-management) must have approval before Increment 2 begins. DEC-31.1 (DEC-04) and DEC-31.4 give this approval. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-31.4): The custom field sort rule CF-15 (01-work-management) must have approval before Increment 3 begins. DEC-31.4 gives this approval. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-31.4): The RAG rule PR-05 (01-work-management) and the section 2.6 notes in 03-access-control must have approval before Increment 4 begins. DEC-31.4 gives this approval for PR-05. A selected DEC or a C rule decides most section 2.6 notes. C (LIF-03, DEC-37.3): DEC-37.3 gives this approval for the LIF-03 part of note 9. C (DEC-61.1, DEC-61.2, DEC-61.3): DEC-61.1 and DEC-61.2 give this approval for notes 8 and 12. Every section 2.6 note has its approval. The condition is met, and Increment 4 can begin. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: Notes 8 and 12 and the LIF-03 part of note 9 still need this approval (03-access-control, section 2.6)." (revised 2026-12-29, DEC-61) Superseded by DEC-61: "P: Notes 8 and 12 still need this approval, because no C rule or selected DEC decides them (03-access-control, section 2.6)."
- C (DEC-31.4): The RAG reporting rule M-09 (02-reporting) must have approval before Increment 5 begins. DEC-31.4 gives this approval. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

DEC-27 and DEC-28 are confirmed (C). The DEC-27 clauses are no longer part of the OI-05 approval scope. C (DEC-37.3): The detail rules in the list that follows are scope-note IDs of DEC-31.4. The approver confirmed the scope. Their due gates are C. Their P parts are C, except the parts that stay P for another reason (07-decision-register, sections 5.10 and 5.16). The parts that DEC-28 or DEC-29 decide are C. (added 2026-12-02, R-044, R-045, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The detail rules added for the independent review are proposals (P), and OI-05 now covers them (see 07-decision-register). The due gates that follow are proposals." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The detail rules in the list that follows are scope-note IDs of DEC-31.4. Their P parts and their due gates stay P until the approver confirms the DEC-31.4 scope (07-decision-register, section 5.10)."

- C (DEC-37.3): The authority and client-purge rules AC-28 and AC-29 (03-access-control) and the action-by-state matrix LIF-03 (01-work-management) must have approval before Increment 2 begins. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The person-field rule CF-16, the project-move rule CF-17 and the archive truth table D-06 (01-work-management) must have approval before Increment 3 begins. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The report filter matrix RCF-07 (02-reporting) must have approval before Increment 5 begins. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-37.3): The export maximum rule EX-02 and the CSV formula-escaping policy RP-09 (02-reporting) must have approval before Increment 6 begins. C (DEC-08, DEC-28.2): The numeric maximum values come from the Increment 6 load tests (AT-125). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the second sentence had the marker "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P".
- C (DEC-37.3): The restore reconciliation rule OPS-03 and the redaction rule OPS-04 (04-non-functional-and-operations) must have approval before Increment 7 begins. (revised 2026-12-02, N-012) Superseded (N-012): "The restore reconciliation rule OPS-03, the redaction rule OPS-04 and the live update delivery target … before Increment 7 begins." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

### 2.3 Increment sequence

C (DEC-14, DEC-31.1): The sequence is C, except the parts marked P in the table. These are the parts:

- P: a part whose source rule is P (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: a part whose source rule is P, or that depends on a scope-note ID of DEC-31.4". DEC-37.3 confirmed the scope-note IDs.
- P: a part that plans a test that stays P.

A rule or test that a row names keeps its own C and P parts. The planned increment of a test part follows the marker of that part. Increments 1–4 are revised for DEC-15–DEC-18. Increments 5–6 are revised for DEC-16. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The sequence is P." and the column heading was "Increment · P sequence".

Text added on 2026-12-02 is marked "Added". Text that a decision replaces is kept in a "Superseded" note. All increments are also revised for the independent review and DEC-28. (revised 2026-12-02, R-044, DEC-28)

| Increment · C / P sequence | Deliverable and verification focus |
| :---- | :---- |
| 1 · Executable foundation | Compose stack: FastAPI application (API and worker processes from one image), React front end with its TypeScript build and Dex as the development-only OIDC provider (LOCAL-01). The application connects to the existing development PostgreSQL 17 instance. There is no database container. Automated tests and CI use PostgreSQL 17 in testcontainers (DEC-31.5). (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "React front end with its TypeScript build, PostgreSQL and Dex as the development-only OIDC provider (LOCAL-01)." Persistent model, Okta adapter, explicit administrator bootstrap, canonical authorization selectors and small fixture. Added: the UI uses only the documented, versioned JSON API (OpenAPI), and the service layer enforces all rules (DEC-19). Added: server-side sessions in PostgreSQL with the two SES-01 clocks. The clock values are configuration. DEC-09 approves them before the session build begins (section 2.2, see 07-decision-register). AT-35 passes finally in Increment 7. (revised 2026-12-02, N-012) Superseded (N-012): "They stay the proposed values until DEC-09 is recorded." Added: AT-134 passes in its Increment 1 part. (added 2026-12-02, R-035) A second developer starts/signs in locally. Identity key and basic role/project deny cases pass. GATE-I2 is ready. Superseded by DEC-15: "Compose app/database". (revised 2026-12-02, DEC-15) Added: live events use PostgreSQL `LISTEN/NOTIFY` (DEC-30.2). There is no separate live-event service. Superseded by DEC-30: "PostgreSQL, Redis (real-time pub/sub only) and Dex". (revised 2026-12-02, DEC-30) |
| 2 · First usable project Kanban | Project/task creation, project board, task detail, status control and drag, stable ordering, selected board filters, selected search/My tasks basics, canonical permission checks and concurrency feedback. Include assignment notifications and activity for the task actions delivered in this increment. Added: live board (RT-01, RT-02, RT-07), open-editor change notice (RT-03) and live notifications with the polling fallback (RT-04). Also added: live traffic excluded from the idle clock (RT-05) and live-event access checks (03-access-control, AC-27). Added: administration screens for user roles, suspension, teams and memberships, because there is no generated administration site (DEC-15). Create project and task, move it, reload persistence, use keyboard/narrow view and deny unauthorized direct requests. Added: a second user sees the move within about 1 second without refresh. Run the atomic I2 catalogue. Added: manual card order per board with drag and non-drag reorder (KX-04 revised, KX-10, DEC-23). Also added: board Sort by on standard fields (KX-11, DEC-24) and display IDs such as `T-1042` on cards and in search (KX-02, FND-01, DEC-26). Added: AT-92, AT-95 (project-board parts), AT-96, AT-97 (standard fields) and AT-98 (tasks and projects) pass. (revised 2026-12-02, N-012) Added: the live slice in this increment covers the project board, task detail and assignment notifications. Live team boards and comment notifications are accepted in Increment 3. The live project page and live archive changes are accepted in Increment 4 (see AT-62 and AT-64 in section 5.2). Added: start-up catch-up after a worker or API restart (04-non-functional-and-operations, OPS-01 note). C (JOB-03, DEC-08, DEC-29.2): the export file expiry, in Increment 6 (DEC-47.5). P (OPS-01 note): the outbox and session-purge catch-up. C: AT-130 and AT-136 (Increment 2 parts), AT-133 (Increment 2 part), AT-137 (search part) and AT-139 (project-board part) pass. (revised 2026-12-02, N-012) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "Added: operation without Redis (04-non-functional-and-operations, OPS-01 note)." and "AT-133 (board, page and write parts)". (revised 2026-12-11, DEC-47.5) Superseded by DEC-47.5: "C (JOB-03, DEC-08, DEC-29.2): the export file expiry." and "C: AT-130 and AT-136 (Increment 2 parts), AT-133, AT-137 (search part) and AT-139 (project-board part) pass." |
| 3 · Daily team working | Mixed team boards, comments, comment/status notification completion, task-change history, approved bulk actions and owner/assignee handover support. Added: custom field definitions and values for both tiers on tasks: organisation task fields and project custom fields on tasks, all nine field types (CF-01–CF-04, CF-06, CF-08–CF-14). Added: administration screens for field definitions. Added: the durable job worker (P: the proposed Procrastinate library, see ARCHITECTURE.md and ADR-0008) runs select-option removal mapping (CF-10). One shared task operates across boards without duplicate counts. Selected notifications respect current access. Inactive ownership/assignment and bulk cases pass. Added: custom field validation, retire/restore, type change, limit, activity, board filter and promotion cases pass for tasks (AT-54–AT-61). Added: board Sort by on custom fields (KX-11, CF-15, DEC-24). AT-97 (custom fields) and AT-99 (no reminders or notifications) pass. (revised 2026-12-02, DEC-16, DEC-21, DEC-24) Added: person-field cardinality and the person picker (CF-16, DEC-28). Custom values on a project move (CF-17, DEC-28). Option removal mapping in one transaction (CF-10). AT-122 and AT-123 pass. (revised 2026-12-02, R-007, R-027, R-030, DEC-28) Added: the team-board parts of AT-95 and AT-139 pass. (added 2026-12-02, N-012) C (DEC-55.2): Added: AT-140–AT-145 pass. (added 2026-12-25, DEC-55.2) C (DEC-60.6): David Tidey accepted Increment 3 on 2026-12-28 under "Feature acceptance" (TEST-01), on the acceptance commit `ac06552`. All 671 Increment 3 child cases pass, and no case is deferred. The Increment 4–7 parts of the parent tests have no verdict yet. (added 2026-12-28, DEC-60) |
| 4 · Project oversight and content lifecycle | Project overview, dates/status/counts, risks/issues and written updates, correction/withdrawal policy, owner/grant management and approved archive/closed-project rules. Added: organisation fields on projects, organisation risk/issue fields and project custom fields on risks/issues, including "required when created" (CF-05) and the "Contributors only" mark (03-access-control). Owner/responsible-person boundaries and visible/withdrawn content cases pass. Correction does not inadvertently refresh progress age. Added: AT-54–AT-58 pass for projects and risks/issues. Added: manual RAG rating with reason and history (PR-02, PR-05, DEC-22). AT-91 and AT-93 pass. (revised 2026-12-02, DEC-16, DEC-22) C (LIF-03 and D-06, DEC-37.3): Added: the action-by-state matrix (LIF-03) and the parent/child archive truth table (D-06). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (LIF-03 and D-06, scope-note IDs)". C: The DEC-27 RAG rules (no change while archived, return to Not rated). AT-120 and AT-121 (boards and counts) pass. (revised 2026-12-02, R-026, R-045, R-048, DEC-28) Added: the risk/issue part of AT-98 passes. (added 2026-12-02, N-012) C (DEC-52.5): Added: bulk archive of Done tasks (BK-01), with the archive writes (DEC-46.4). (added 2026-12-20, DEC-52.5) C (DEC-62.18): On 2026-12-29 David Tidey approved the design and the build plan of `docs/specs/147-increment-4-design.md` as the Increment 4 plan. The answers DEC-62.1–DEC-62.17 apply. P (spec 147, DEC-62.18): The build packets I4-00–I4-19 of the spec deliver this row. The design detail of the spec stays P. (added 2026-12-29, DEC-62) |
| 5 · On-screen dashboards and reports | Portfolio/project/team dashboards, four report views, five attention indicators, standard filters, current-state charts/tables and role-specific drill-through. Added: custom field filters and grouping (RCF-01, RCF-02) and no attention flags from custom fields (RCF-05, RCF-06). Dashboards do not update live (RT-06). Counts and flags reconcile. Date boundaries and filter semantics pass. Viewers receive only allowed aggregates/records. Added: AT-66 (dashboard part), AT-67 and AT-69 (on-screen part) pass. Added: RAG in standard filters, dashboards and M-09 counts, separate from the attention indicators (DEC-22). AT-47 (revised), AT-94 (on-screen part) and AT-99 (flags) pass. (revised 2026-12-02, DEC-16, DEC-17, DEC-21, DEC-22) C (RCF-07, DEC-37.3): Added: the report filter matrix (RCF-07). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RCF-07, a scope-note ID)". C: No dashboard "new changes" hint (RP-08 withdrawn, DEC-28). AT-121 (reports) and AT-124 pass. (revised 2026-12-02, R-016, R-028, R-048, DEC-28) Added: the report filter part of AT-61 passes. (added 2026-12-02, N-012) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "the report filter part of AT-61 and the report part of AT-133 pass". |
| 6 · PDF and CSV outputs | Chosen export worker, Summary/Detailed PDFs, four CSV mappings, current-permission download checks, bounded temporary output cleanup and rendering protections. Added: `cf_` CSV columns (RCF-03) and custom fields in Summary and Detailed PDFs (RCF-04). Complete matching populations, no silent partial files, long narratives/large input/resource failures, revoked access and renderer-resource denial tested. Added: AT-68 and AT-69 (export part) pass. Added: RAG columns in CSV and RAG with its reason in both PDFs (DEC-22). AT-94 (export part) passes. (revised 2026-12-02, DEC-16, DEC-22) Added: load tests set the supported maximum for each report and mode. A request over it is refused, and there is never a partial file (EX-02, DEC-28). C (RP-09, DEC-37.3): CSV formula-escaping policy (RP-09). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09, a scope-note ID)". C: Project custom fields only under an explicit one-project scope (RCF-03, RCF-04). AT-121 (exports), AT-125, AT-126, AT-137 (CSV part) and AT-138 pass. (revised 2026-12-02, R-011, R-029, R-034, R-049, DEC-28) Added: export files are stored in PostgreSQL with 60-minute retention. Expiry is a database delete, and there is no file volume (DEC-29, see ARCHITECTURE.md, JOB-03). The CSV part of AT-61 passes. (added 2026-12-02, N-012, DEC-29) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "The CSV part of AT-61 and the export part of AT-133 pass." Added (C, DEC-47.5): the export file expiry of the start-up catch-up (the AT-133 export part) and the AT-130 part "with an export running" pass. (added 2026-12-11, DEC-47.5) |
| 7 · Pilot and production readiness | Real-Okta staging verification, network/TLS, selected session/offboarding policy, monitoring, deployment/rollback, backup recovery and agreed browser/accessibility/performance tests. Production inputs closed. Restoration meets confirmed RPO/RTO. Record actual execution evidence and accountable release acceptance. Before the pilot, open item OI-11 holds a restore-test record from the central database service (DEC-31.5). (revised 2026-12-02, DEC-31.5) Added: one API replica, with deploys outside working hours (DEC-28). P (the counts in ARCHITECTURE.md, section 12.1, that AT-132 marks P): The worker containers and their worker processes agree with the counts in ARCHITECTURE.md, section 12.1. (revised 2026-12-02, N-018) Superseded (N-018): "one API replica and one worker". C: Restore reconciliation with access-event replay, fresh sign-in and display-ID advance (OPS-03, DEC-28). Performance mix with dashboards and reports. AT-127, AT-128, AT-129, AT-130 (final), AT-131, AT-132, AT-134 (final) and AT-136 (final) pass. AT-135 is not adopted (DEC-31.3). (revised 2026-12-02, R-012, R-013, R-033, R-039, R-041, R-042, R-043, R-051, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "AT-134 (final), AT-135 (only if the OPS-02 automation is selected) and AT-136 (final) pass." |

DEC-18 scope boundary: no increment delivers these items (see 07-decision-register, DEC-18):

- calendar, timeline/Gantt or other view types
- automations
- formula or relation fields
- task dependencies
- file attachments
- recurring items
- time tracking
- forms
- email notifications
- a PWA
- saved personal views
- Monday.com import.

No migration from Monday.com or any other tool is required (DEC-25).

### 2.4 First usable slice

Create a project → create a task with a responsible team → display the project board → change task status → reload and verify persistence. Include server-side authorisation from the start. Add mixed team views, discussion and project reporting in subsequent increments.

Added (C, DEC-14, DEC-17): A second signed-in contributor who views the same board must see the status change within about 1 second, without a manual refresh. The slice is still complete only after the reload check passes. (revised 2026-12-02, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Note (C, DEC-36): the demo slice is this slice without its live part. The live part is the second signed-in contributor who sees the change within about 1 second. The demo slice can start before GATE-I2 passes (section 2.1). This slice is complete only after its live part and the reload check pass. The live part waits for GATE-I2. The demo slice records task activity for task creation and each status change (ACT-01, KX-08). The activity display waits for GATE-I2. (added 2026-12-05, DEC-36)

## 3. Development and handover requirements

**DEV-01  C / P.** C: The development team owns the application, hosting, monitoring and recovery. C (DEC-31.5): the central database service provides the database, its backups, point-in-time recovery and database restore. (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "C: The development team owns the application, hosting, monitoring, backups and recovery." P: Human maintainers review AI-generated changes before merge/release and verify behaviour with executed checks, in agreement with official AI-tool guidance. (Source: 00-overview, References — v1.11 source [24].)

**DEV-02  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the last sentence began "Provide deterministic small and scale fixture profiles (FIX-01, FIX-02), migrations". C (DEC-06, LOCAL-02, DEC-15): A clean checkout starts the application and the development-only OIDC provider through documented Compose configuration. C (DEC-31.5): The application connects to the existing development PostgreSQL 17 instance. P (open item OI-14): Each developer uses personal, development-only credentials for that instance (07-decision-register, OI-14). C (DEC-31.5): Automated tests and CI use PostgreSQL 17 in testcontainers (DEC-31.5). (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "A clean checkout starts the application, PostgreSQL and the development-only OIDC provider through documented Compose configuration." C (DEC-06): LOCAL-01/02 (ARCHITECTURE.md) define genuine local sign-in and production rejection. C (DEC-14): Provide deterministic small and scale fixture profiles (FIX-01, FIX-02). P (development handover practice, 07-decision-register, section 2): Provide migrations and documented app/check commands.

C (DEC-06, DEC-08, DEC-15): Added: the application comprises the FastAPI API and worker processes and the built React front end. The local stack also starts Dex in its development profile. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". Superseded by DEC-15: "starts app/PostgreSQL". (revised 2026-12-02, DEC-15) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "The local stack also starts Redis for real-time pub/sub, and Dex in its development profile."

Note (C, DEC-38): Playwright (`@playwright/test`) is the browser test tool under DEC-11. Playwright runs the local smoke tests of the sign-in, the demo slice and the browser state after sign-out. The `E2E` workflow runs them on push to `main` and on manual start (DEC-39). Chromium only. The `E2E` job is not a required check (DEC-39). The manual clean-checkout run stays the GATE-I2 evidence (DEC-35). Other browsers and the AT-108 browser cases are open item OI-16 (07-decision-register). (added 2026-12-06, DEC-38) (revised 2026-12-06, DEC-39) Superseded by DEC-39: "For now, it runs local smoke tests only: the sign-in, the demo slice and the browser state after sign-out, with Chromium only." and "A CI job, other browsers and the AT-108 browser cases are open item OI-16 (07-decision-register)."

**DEV-03  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Keep repository guidance and one canonical versioned requirements source with generated readable views." P (development handover practice, 07-decision-register, section 2): Keep repository guidance. C (DOC-01, DEC-14): Keep one canonical versioned requirements source with generated readable views. The canonical source is the Markdown document set in the repository:

- `docs/requirements/` 00-overview, 01-work-management, 02-reporting, 03-access-control, 04-non-functional-and-operations, 06-delivery-and-acceptance and 07-decision-register
- `docs/ARCHITECTURE.md` (document number 05)
- `docs/adr/` architecture decision records.

C (DOC-01, TEST-01, DEC-14): The permission catalogue lives only in 03-access-control. Decisions and findings live only in 07-decision-register. Atomic acceptance cases derive from this document (TEST-01). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DOC-01, DEC-14): Do not independently edit Word, JSON or other derived copies. Regenerate them together from the Markdown source. P (development handover practice, 07-decision-register, section 2): Version code, locks (Python and TypeScript), migrations, OpenAPI contract, checks and runbooks. Exclude production secrets. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of the first two sentences was "P". Superseded: "The v1.11 build pack includes section Markdown, a permission catalogue, decisions/findings and atomic acceptance cases." (revised 2026-12-02, document-set split; DEC-15)

**DEV-04  P.** Use small reviewable changes and tests derived from these acceptance criteria, prioritising access control, shared tasks, stale updates, identity and persistence. Added: give the same priority to live-event access (03-access-control, AC-27) and custom field permissions (03-access-control, AC-23–AC-26). Record actual check results and maintain the deployment/restore runbook. (revised 2026-12-02, DEC-16, DEC-17)

## 4. Fixtures and acceptance handover

**FIX-01  C / P.** (revised 2026-12-04, DEC-14, DEC-31.1) Superseded by DEC-31: the marker was "P". The bullets marked P are the P parts. Provide a small deterministic profile for ordinary local/CI work: 12 accounts, four teams, 12 projects, 80 tasks, 160 comments, 16 risks/issues and 16 updates. Cover all roles, grants, lifecycle/workflow/archive states, zero/multiple/inactive-only assignees and boundary dates. Use synthetic identities, a fixed seed and an injected reference clock.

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
- values at each CF-11 boundary (text 500, long text 10,000 and URL 2,000 characters, and number ±10^15 with 6 decimal places), Unicode text and empty values.

Added (revised 2026-12-02, DEC-21, DEC-22, DEC-23): The small profile also contains:

- RAG ratings in all four states (Red, Amber, Green, Not rated), including projects with a RAG history of several entries and Completed or Cancelled projects with a RAG rating
- manual card orders on project boards and on team boards, where the two orders differ for the same tasks
- task custom fields used as a due date (date), priority (single-select) and labels (multi-select), with past, today and future dates (AT-99).

Added (revised 2026-12-02, R-007, R-030, R-034, R-048): The small profile also contains:

- person fields set to single and set to multiple, including a multiple field with 20 people (CF-16, DEC-28.3) (revised 2026-12-04, DEC-31)
- tasks with values in project custom fields, ready to move to another project whose readers cannot read the source project (CF-17, DEC-28.1) (revised 2026-12-04, DEC-31)
- C (D-06, DEC-37.3): every combination of project and task archive flags in D-06, for projects in each lifecycle status (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06, a scope-note ID)".
- C (RP-09, DEC-37.3): text values that start with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return (RP-09). These values are in titles, names, RAG reasons, option labels and custom text fields. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09, a scope-note ID)".

Added (2026-12-02, N-021): The 12 accounts of the small profile cannot supply 20 and 21 distinct people for one person field. Add a dedicated person-field fixture with at least 21 enabled people who are eligible for the person picker (CF-16). AT-122 uses it for the 20-person and 21-person cases. The fixture uses synthetic identities, like FIX-01.

**FIX-02  C / P.** (revised 2026-12-04, DEC-14, DEC-31.1) Superseded by DEC-31: the marker was "P". Provide a separate scale profile: 350 accounts, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a largest board of 5,000 tasks. The tests use 30 mixed active users. P: 00-overview (glossary) gives the definition of an active user for the workload measurement.

Distribution: 40,000 project tasks, 10,000 operational tasks, 1,000 risks/issues and 1,000 updates. Include long text, denied/restricted paths and export/revocation cases. These are workload assumptions, not business limits. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Proposed distribution:".

Added (revised 2026-12-02, DEC-16): The scale profile also contains organisation fields of all nine types on projects, tasks and risks/issues. It also contains project custom fields of all nine types on tasks and risks/issues only (CF-02). (revised 2026-12-02, R-047) At least one record type has the CF-11 maximum of 50 active organisation fields. The project with the largest board has the maximum of 30 active project custom fields.

Populate values on every record type at realistic density, including long text and multi-select values. Include one select field with 100 options. Use these values for board filter, report filter, grouping, CSV and PDF performance and export checks. The exact value density is a workload assumption to record, not a business limit.

Added (revised 2026-12-02, DEC-22, DEC-23): The scale profile also contains RAG ratings in all four states with history, and manual card orders on project boards and team boards, including the largest board. Use them for RAG filter, M-09, reorder and board sort performance checks.

Added (revised 2026-12-02, R-011, R-042, R-047): The generator derives field applicability from CF-02. A separate fixture check confirms that no project custom field targets a project record. The scale profile also contains the export load-test workloads for EX-02:

- maximum-width rows (every active organisation field of the record type)
- text at the CF-11 maximum lengths in Detailed content
- skewed data with one very large project and one very large team.

Use the scale profile for the performance mix in AT-131.

**FIX-03  C.** (revised 2026-12-04, DEC-14, DEC-31.1) Superseded by DEC-31: the marker was "P". Version the generator/schema and refuse production fixture loading. Compute expected actor-specific counts independently of production selectors. Added: also compute expected custom field filter, grouping and export results independently of production selectors.

Use the scale fixture for performance/export/recovery gates, not every low-impact edit. No real people, credentials or external messages are required. (revised 2026-12-02, DEC-16)

**TEST-01  C.** (revised 2026-12-04, DEC-14, DEC-31.1) Superseded by DEC-31: the marker was "P". Retain AT-01–AT-69, and the access tests from AT-70 onward in 03-access-control, as parent aliases. The build pack splits them into independently verifiable child cases. Each child case has basis, setup, action, one expected outcome, source requirements and execution state. New cases reference KX/FND/MY/NT/PUB/POL/JOB/LOCAL contracts, and the CF, RT, RCF and AC-23–AC-27 rules. Every application case is Not run. A test plan is not implementation evidence.

Superseded: "Retain AT-01–AT-53 as parent aliases". Added: AT-93–AT-99 in this document and AT-91–AT-92 in 03-access-control are also parent aliases. New cases also reference PR-05, KX-10, KX-11, CF-15 and M-09. (revised 2026-12-02, DEC-16, DEC-17, DEC-21–DEC-24, DEC-26)

Added: AT-120–AT-139 in this document and AT-100–AT-111 in 03-access-control are also parent aliases. AT-112–AT-119 are not used. (revised 2026-12-02, N-013) New cases also reference LIF-03, D-06, CF-16, CF-17, RCF-07, EX-02, RP-09, OPS-03, OPS-04, AC-28, AC-29 and DEC-28.

C (DEC-55.2): AT-140–AT-145 in this document are also parent aliases. (added 2026-12-25, DEC-55)

Each atomic child case is mapped to the first increment that delivers both its feature and its fixture data. The case record holds that increment. A parent is reported as passed only when all its child cases pass. (revised 2026-12-02, R-044, DEC-28)

**DOC-01  C.** (revised 2026-12-04, DEC-14, DEC-31.1) Superseded by DEC-31: the marker was "P". The repository document set is the Markdown files listed in DEV-03: requirement documents 00–04, 06 and 07, ARCHITECTURE.md (number 05) and the ADRs. Each requirement lives in exactly one document. Other documents refer to its ID. Canonical policy, decision and findings data, atomic acceptance cases and delivery/deployment/fixture contracts derive from these documents. Generate review and build views together from them.

Adopt one versioned source at handover and regenerate derivatives. Never maintain more than one independent permission definition. Preserve C/P/O markers in AI coding prompts and cite requirement/decision IDs for each change. Superseded: "The accompanying repository pack contains section Markdown, canonical policy/decision/findings JSON, atomic acceptance and delivery/deployment/fixture contracts … never maintain three independent permission definitions." (revised 2026-12-02, document-set split)

## 5. Acceptance tests

### 5.1 Conventions

Use these scenarios as implementation checks. C criteria verify agreed behaviours. P criteria verify the proposed design if adopted. Use at least two teams, a cross-team project, an operational task and several users for the tests.

Access tests and the access-control test boundary are in 03-access-control. Where a functional test that follows touches a permission, the tests for the deny cases are there.

### 5.2 Acceptance test index

C (DEC-14, TEST-01): The planned increment column shows the first increment in which each test is expected to pass. The planned increment of a test part follows the marker of that part: C for a C part and P for a P part. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The planned increment column is P." and the column heading was "Planned increment (P)".

| ID | Basis | Subject | Location | Planned increment (C / P) |
| :---- | :---: | :---- | :---- | :---: |
| AT-01 | C | Project creation and initial owner | This document, 5.3 | 2 |
| AT-02 | C | Owner manages project records | This document, 5.3 | 4 |
| AT-03 | C | Project list status and column counts | This document, 5.3 | 4 |
| AT-04 | C | Project and team board membership | This document, 5.3 | 3 |
| AT-05 | C | One responsible team, equal assignees | This document, 5.3 | 2 |
| AT-06 | C | Four workflow columns | This document, 5.3 | 2 (team board in 3) |
| AT-07 | C | Cross-team editing, viewers cannot write | This document, 5.3 | 2 |
| AT-08 | C | Comments, edit and hide | This document, 5.3 | 3 |
| AT-09 | P | Shared task across two boards | This document, 5.3 | 3 |
| AT-10 | C / P | Task reassigned between teams | This document, 5.3 | 3 |
| AT-11 | C | Single counting of a shared task | This document, 5.3 | 3 |
| AT-12 | C | Risks/issues separate from tasks | This document, 5.3 | 4 |
| AT-13 | C | New task defaults and transitions | This document, 5.3 | 2 |
| AT-14 | C | Restricted project grants | 03-access-control | 1 (grant management in 4) |
| AT-15 | P | Removal of access routes | 03-access-control | 1 (tasks in 2, comments in 3) |
| AT-16 | C | Ungranted user and restricted tasks | 03-access-control | 1 (My tasks and task create form in 2, team board in 3) |
| AT-17 | C | Task project-link authority | 03-access-control | 2 |
| AT-18 | C | Permitted project-link change | 03-access-control | 2 (comments in 3) |
| AT-19 | C | Owner transfer | 03-access-control | 4 |
| AT-20 | C | First sign-in admission | 03-access-control | 1 |
| AT-21 | C | Issuer/subject identity | 03-access-control | 1 |
| AT-22 | C | Viewer at first admission | 03-access-control | 1 (local grant of Contributor in 2) |
| AT-23 | C / P | User not assigned in Okta | 03-access-control | 1 |
| AT-24 | C / P | Local permission changes and suspension | 03-access-control | 1 (membership and role changes and suspension in 2, grant change in 4) |
| AT-25 | C / P | Project archive and task flags | This document, 5.5 | 4 |
| AT-26 | C | Restore rules for archived work | This document, 5.5 | 4 |
| AT-27 | C | Archive and restore authority | This document, 5.5 | 4 |
| AT-28 | C | Stale write rejection | This document, 5.5 | 2 |
| AT-29 | C / P | Hidden comment placeholder | This document, 5.5 | 3 |
| AT-30 | C / P / O | Session revocation, restart, restore | This document, 5.5 | 7 |
| AT-31 | C / P | Responsive and accessible journeys | This document, 5.6 | 2 (comment journey in 3, final in 7) |
| AT-32 | C / P | Representative workload | This document, 5.6 | 7 |
| AT-33 | C / P | Runbook deployment and network access | This document, 5.6 | 7 |
| AT-34 | C / P | Recovery point and recovery time | This document, 5.6 | 7 |
| AT-35 | C / P | Session limits and suspension | This document, 5.6 | 1 (final in 7) |
| AT-36 | P | Update and rollback rehearsal | This document, 5.6 | 7 |
| AT-37 | C / P | Field boundaries and pagination | This document, 5.6 | 2 |
| AT-38 | C | Viewer is read-only | 03-access-control | 1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4) |
| AT-39 | C / P | Grants do not confer Contributor | 03-access-control | 1 (membership and downgrade in 2, ownership transfer and historical references in 4) |
| AT-40 | C / P | Newcomer starts local environment | This document, 5.7 | 1 |
| AT-41 | C | Viewer task counts without details | 03-access-control | 1 (counts, project board and task routes in 2, team board and discussion in 3) |
| AT-42 | C / P | Report counting of shared tasks and projects | This document, 5.8 | 5 |
| AT-43 | P | Viewer reporting boundary | 03-access-control | 5 |
| AT-44 | C | Filters, populations and reconciliation | This document, 5.8 | 5 (exports in 6) |
| AT-45 | C / P | Target and update date rules | This document, 5.8 | 5 |
| AT-46 | C | Archive and moves in reports | This document, 5.8 | 5 |
| AT-47 | C | No calculated health rating. RAG and five indicators separate (revised, DEC-22) | This document, 5.8 | 5 |
| AT-48 | C | Current position only | This document, 5.8 | 5 |
| AT-49 | C / P | Summary and Detailed PDFs, CSV | This document, 5.8 | 6 |
| AT-50 | C | Dashboards and reports provided | This document, 5.8 | 5 (exports in 6) |
| AT-51 | C | Five manual lifecycle labels | This document, 5.9 | 4 |
| AT-52 | C | Indicator boundary dates | This document, 5.9 | 5 |
| AT-53 | C | Dashboard presentation | This document, 5.9 | 5 |
| AT-54 | C | Custom field tiers and record types | This document, 5.10 | 3 (projects, risks in 4) |
| AT-55 | C / P | Field type validation and value limits | This document, 5.10 | 3 (projects, risks in 4) |
| AT-56 | C | Optional and required fields, display | This document, 5.10 | 3 (required in 4) |
| AT-57 | C | Retire and restore | This document, 5.10 | 3 (projects, risks in 4, reports in 5) |
| AT-58 | C | Type changes and option removal mapping | This document, 5.10 | 3 (projects, risks in 4) |
| AT-59 | C | Definition limits | This document, 5.10 | 3 (projects, risks in 4) |
| AT-60 | C | Custom field activity and audit | This document, 5.10 | 3 (projects, risks in 4) |
| AT-61 | C | Board filters, search and promotion | This document, 5.10 | 3 (report filter in 5, CSV in 6) |
| AT-62 | C | Live board propagation and drag | This document, 5.11 | 2 (team board in 3, project page and archive in 4) |
| AT-63 | C | Open editor change notice | This document, 5.11 | 2 |
| AT-64 | C | Live notifications and polling fallback | This document, 5.11 | 2 (comment notifications in 3) |
| AT-65 | C | Reconnect refetch | This document, 5.11 | 2 |
| AT-66 | C | Live traffic, idle session and dashboards | This document, 5.11 | 2 (dashboards in 5) |
| AT-67 | C | Custom field report filters and grouping | This document, 5.12 | 5 |
| AT-68 | C | Custom fields in CSV and PDF | This document, 5.12 | 6 |
| AT-69 | C | No attention flags from custom fields | This document, 5.12 | 5 (exports in 6) |
| AT-70 | C | Organisation custom field administration | 03-access-control | 3 (projects, risks in 4) |
| AT-71 | C | Project custom field administration | 03-access-control | 3 (risks in 4) |
| AT-72 | C | Hidden project custom field definitions | 03-access-control | 3 (reports in 5) |
| AT-73 | C / P | Custom field values on tasks | 03-access-control | 3 |
| AT-74 | C | Custom field values on projects and risks/issues | 03-access-control | 4 |
| AT-75 | C | Update with a field key of another project | 03-access-control | 3 |
| AT-76 | C | "Contributors only" fields for a Portfolio viewer | 03-access-control | 4 (dashboard in 5, PDF and CSV in 6) |
| AT-77 | C | "Contributors only" field keys in viewer requests | 03-access-control | 4 (reports in 5) |
| AT-78 | C | Export downloads after a disclosure change | 03-access-control | 3 (archive revision checks in 4, export jobs in 6) |
| AT-79 | C | Operational task custom field values | 03-access-control | 3 (team CSV in 6) |
| AT-80 | C | Person field and an ungranted person | 03-access-control | 3 |
| AT-81 | C | Person field with a deactivated user | 03-access-control | 3 |
| AT-82 | C | Project custom fields after a project move | 03-access-control | 3 |
| AT-83 | C | Viewer live subscriptions | 03-access-control | 2 (team board in 3, project page in 4) |
| AT-84 | C | Team board live events and restricted tasks | 03-access-control | 3 |
| AT-85 | C | Project page live events for a Portfolio viewer | 03-access-control | 4 |
| AT-86 | C | Operational task live events | 03-access-control | 2 (team board in 3) |
| AT-87 | C | Live events for a hidden comment and a withdrawn update | 03-access-control | 3 (progress update and project page in 4) |
| AT-88 | C / P | Subscription closure on access loss | 03-access-control | 2 (grant removal in 4) |
| AT-89 | C | Live connection and session deadlines | 03-access-control | 2 |
| AT-90 | C | No replay after access loss | 03-access-control | 2 |
| AT-91 | C | RAG rating authority and viewer read | 03-access-control | 4 (dashboards and reports in 5, PDF and CSV in 6) |
| AT-92 | C | Reorder denial and restricted-board reorder | 03-access-control | 2 (team board in 3) |
| AT-93 | C | RAG set, history and reason rules | This document, 5.13 | 4 |
| AT-94 | C / P | RAG in filters, dashboards, CSV and PDFs | This document, 5.13 | 5 (exports in 6) |
| AT-95 | C | Manual reorder and per-board order | This document, 5.13 | 2 (team board, comments and team change in 3, restore in 4) |
| AT-96 | C | Non-drag reorder, concurrency, live propagation | This document, 5.13 | 2 |
| AT-97 | C | Board Sort by | This document, 5.13 | 2 (custom fields in 3, reports and dashboards in 5) |
| AT-98 | C | Display IDs | This document, 5.13 | 2 (risks/issues in 4) |
| AT-99 | C | Custom fields as due date, priority and labels | This document, 5.13 | 3 (flags and reports in 5) |
| AT-100 | C | No client sequence on live frames | 03-access-control | 2 (team board in 3) |
| AT-101 | C | Task that leaves a team board | 03-access-control | 3 |
| AT-102 | C / P | Revocation during hand-off | 03-access-control | 2 (grant removal in 4) |
| AT-103 | C | RAG history access | 03-access-control | 4 (PDF and CSV in 6) |
| AT-104 | C | Hidden cards in a team board column | 03-access-control | 3 |
| AT-105 | C | Project-link attach and visibility confirmation | 03-access-control | 2 (comments in 3) |
| AT-106 | C | Write authority under concurrent revocation | 03-access-control | 2 (bulk team change in 3, RAG change in 4) |
| AT-107 | C | Client purge on partial access loss | 03-access-control | 2 (team board in 3, grant removal and project page in 4) |
| AT-108 | C | Browser state after sign-out and account switch | 03-access-control | 1 (browser cases in 2) |
| AT-109 | C / P | No team filter for a Portfolio viewer | 03-access-control | 1 (dashboards and reports in 5) |
| AT-110 | C / P | Administrator bootstrap | 03-access-control | 1 (bootstrap command in 2) |
| AT-111 | C / P | Last-administrator recovery | 03-access-control | 1 (suspension, refused downgrade and recovery command in 2) |
| AT-120 | C | Action-by-state matrix | This document, 5.14 | 4 |
| AT-121 | C / P | Parent/child archive truth table | This document, 5.14 | 4 (reports in 5, exports in 6) |
| AT-122 | C / P | Person-field cardinality and picker | This document, 5.14 | 3 |
| AT-123 | C | Custom values on a project move | This document, 5.14 | 3 (CSV and PDF in 6) |
| AT-124 | C | Report and field-type filter matrix | This document, 5.14 | 5 |
| AT-125 | C / P | Supported export maximum | This document, 5.14 | 6 |
| AT-126 | C / P | CSV formula escaping | This document, 5.14 | 6 |
| AT-127 | C | Restore reconciliation and access replay | This document, 5.14 | 7 |
| AT-128 | C | Display-ID sequence after a restore | This document, 5.14 | 7 |
| AT-129 | C | Telemetry and log redaction | This document, 5.14 | 7 |
| AT-130 | C | Live-update metric | This document, 5.14 | 2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7) |
| AT-131 | C / P | Performance mix with dashboards and reports | This document, 5.14 | 7 |
| AT-132 | C / P | One API replica and deploy downtime | This document, 5.14 | 7 |
| AT-133 | C / P | Start-up catch-up after a restart (revised, DEC-30) | This document, 5.14 | 2 (export file expiry in 6) |
| AT-134 | C | Session idle tolerance and several tabs | This document, 5.14 | 1 (final in 7) |
| AT-135 | Not adopted (DEC-31.3). Superseded by DEC-31: the marker was "P" | Automatic leaver handling, if selected | This document, 5.14 | 7 |
| AT-136 | C / P | Usability checklist and optimistic feedback | This document, 5.14 | 2 (final in 7) |
| AT-137 | C / P | Display-ID lookup and CSV identifier | This document, 5.14 | 2 (CSV in 6) |
| AT-138 | C / P | Explicit one-project scope in CSV and PDF | This document, 5.14 | 6 |
| AT-139 | C | Reorder actions and cross-column drops while sorted | This document, 5.14 | 2 (team board in 3) |
| AT-140 | C | Status-change notifications | This document, 5.15 | 3 |
| AT-141 | C | Bulk assignee replacement and team change | This document, 5.15 | 3 |
| AT-142 | C | Team retirement checklist | This document, 5.15 | 3 |
| AT-143 | C | Owner and assignee handover support | This document, 5.15 | 3 |
| AT-144 | C | KX-07 usable position on Back to board | This document, 5.15 | 3 |
| AT-145 | C | Custom fields in the task create form | This document, 5.15 | 3 |

Index revised 2026-12-02 (R-044): AT-62 and AT-64 show the later increments for their team-board, comment, project-page and archive parts. AT-100–AT-139 added.

Index revised 2026-12-02 (N-012, N-013): AT-61, AT-95, AT-98, AT-133 and AT-139 show the later increments for parts whose features come later. The access tests from the independent review are AT-100–AT-111.

Index revised 2026-12-02 (DEC-30): AT-133 now has one part, in Increment 2. Superseded by DEC-30: AT-133 "Operation without Redis", increments "2 (reports in 5, exports in 6)".

Index revised 2026-12-04 (DEC-31): the Basis column shows the DEC-31 markers of the tests in this document and in 03-access-control. Superseded by DEC-31: the old bases were these:

- "P": AT-10–AT-13, AT-25, AT-26, AT-28, AT-29, AT-31, AT-32, AT-35, AT-37, AT-40, AT-42, AT-46 and AT-54–AT-69
- "P": AT-91–AT-99, AT-100–AT-111, AT-120–AT-134 and AT-136–AT-139
- "C / P": AT-27, AT-44, AT-51 and AT-52
- "P / O": AT-30.

Index revised 2026-12-06 (DEC-37): AT-46, AT-62, AT-63, AT-120, AT-123, AT-124, AT-127, AT-129 and AT-130 are C. Their P parts waited only for a scope-note ID (DEC-37.3). Superseded by DEC-37: the old basis of these tests was "C / P".

Index revised 2026-12-06 (DEC-37.3, DEC-37.4, DEC-37.8): the rows of the 03-access-control tests show the DEC-37 markers of that document. DEC-37.4 adopts AT-16, AT-21, AT-22, AT-24 and AT-70–AT-90. AT-18 and AT-105 follow 03-access-control, section 2.1 (DEC-37.8). AT-106–AT-108 follow AC-28 and AC-29 (DEC-37.3). Superseded by DEC-37: the old bases were AT-16 "P", AT-18 "P", AT-21 "P", AT-22 "C / P", AT-24 "P" and AT-70–AT-90 "P". The AT-100–AT-111 row said "AT-100, AT-101, AT-103 and AT-104 are C. AT-106 is P. The others are C / P".

Index revised 2026-12-11 (DEC-47.4): AT-06 shows its team board part in Increment 3. Superseded by DEC-47.4: AT-06 "2".

Index revised 2026-12-11 (DEC-47.5): AT-130 shows the part "with an export running" in Increment 6. AT-133 shows the overdue export file expiry in Increment 6. Superseded by DEC-47.5: AT-130 "2 (final in 7)" and AT-133 "2".

Index revised 2026-12-20 (DEC-50.1): each test of 03-access-control shows its planned increment. The AT-70–AT-90 row and the AT-100–AT-111 row split into one row for each test. AT-112–AT-119 are not used. The values apply the TEST-01 rule. A part maps to the first increment that delivers its feature and its fixture data. Each entry names each later part with its increment (section 2.1, TEST-01). The sources are these:

- the Increment rows of section 2.3
- the test plans of packets 007, 008 and 009 for the Increment 1 parts
- the replacement gates of DEC-37.12 and DEC-45.15, and DEC-47.2
- the Increment 2 catalogue, sections 9.2 and 10 (DEC-47.10)
- the Increment 3 plan of spec 065 (DEC-52.16).

Superseded by DEC-50.1: the rows of AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-91 and AT-92 showed "—". The two group rows were "\| AT-70–AT-90 \| C / P \| Access tests for custom fields and live events. AT-73 and AT-88 are C / P. The others are C \| 03-access-control \| — \|" and "\| AT-100–AT-111 \| C / P \| Access tests from the independent review, including AC-28 and AC-29 (AT-112–AT-119 are not used). AT-100, AT-101 and AT-103–AT-108 are C. AT-102 and AT-109–AT-111 are C / P \| 03-access-control \| — \|".

Index revised 2026-12-20 (DEC-50.3): AT-130 shows its team board and two-board samples in Increment 3 and its project page sample in Increment 4. The text of AT-130 does not change. Superseded by DEC-50.3: AT-130 "2 (export running in 6, final in 7)".

Index revised 2026-12-20 (DEC-50.4): AT-95 shows its comment and team-change parts in Increment 3 and its restore part in Increment 4. The text of AT-95 does not change. Superseded by DEC-50.4: AT-95 "2 (team board in 3)".

C (DEC-50.3, DEC-50.4): AT-130.11–AT-130.13 and AT-95.12–AT-95.14 of the Increment 2 catalogue are not Increment 2 cases. (added 2026-12-20, DEC-50)

Index revised 2026-12-29 (DEC-61.2): AT-92 is C, because note 12 of 03-access-control, section 2.6, is C. The text of AT-92 does not change. Superseded by DEC-61.2: AT-92 basis "C / P".

Index revised 2026-12-29 (DEC-62.3, DEC-62.11): AT-19 is C, because DEC-62.3 adopts the owner transfer rules of D-02 (03-access-control). AT-93 is C, because DEC-62.11 adopts its P parts, the RAG default and the reason limit of PR-02. The text of AT-19 and AT-93 does not change. Superseded by DEC-62.3: AT-19 basis "P". Superseded by DEC-62.11: AT-93 basis "C / P".

Index revised 2026-12-25 (DEC-55.1): AT-31, AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123 name their later parts. The values apply the TEST-01 derivation of `docs/acceptance/increment-3-catalogue.md`, section 10. AT-31 shows its comment journey in Increment 3 (DEC-47.7). The text of these tests does not change. Superseded by DEC-55.1: AT-31 "2 (final in 7)", AT-57 "3", AT-58 "3", AT-59 "3", AT-60 "3", AT-70 "3", AT-71 "3", AT-97 "2 (custom fields in 3)", AT-99 "3 (flags in 5)" and AT-123 "3".

Index revised 2026-12-25 (DEC-55.2): AT-140–AT-145 added, in section 5.15.

### 5.3 Core workflows

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-01 | C | Given an admitted contributor/administrator, creating a project adds it to the combined list with a board. The creator is its initial owner. Portfolio viewers cannot create projects. |
| AT-02 | C | Given a project, its owner can record dates, priority, status and updates, and create risks/issues. An ordinary non-owner cannot change those project records. |
| AT-03 | C | Given a project with tasks in every column, the project list shows manual project status and counts for all four columns. Finishing all tasks does not change manual project status. |
| AT-04 | C | Given one project with tasks owned by Teams A and B, its board shows both sets. Each team board includes only its own tasks plus that team's operational tasks. |
| AT-05 | C | Given a task, it has one responsible team and can have multiple equal assignees. There is no special lead-assignee privilege. |
| AT-06 | C | Given any project or team board, it uses To Do, In Progress, Blocked and Done. Moving a card into Blocked represents blocked progress. |
| AT-07 | C | Given a visible task, an unassigned contributor from another team can edit it and move its card. Team/assignment do not restrict editing. Portfolio viewers cannot write. |
| AT-08 | C | A contributor with task access can comment and edit their own comment. Another ordinary user cannot edit it. An administrator can hide it, and the comment stays retained. Viewers cannot comment. |
| AT-09 | P | Given a project task on two boards, a user changes its status or adds a comment through one board. When either view is reloaded, the result is the same saved task and discussion. |
| AT-10 | C / P | C (TK-01, TK-02, KX-02 by DEC-03): Given a task reassigned from Team A to Team B, it leaves A's active board and appears on B's board. Its ID remains unchanged. P (the P parts of D-01 and of 01-work-management, section 5.1): It appears on B's next load. Its project and comments remain unchanged. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P", and the text said "it leaves A's active board and appears on B's next load. Its ID, project and comments remain unchanged." |
| AT-11 | C | C (DB-05 by DEC-10, 01-work-management, section 5.1): Given one task with three assignees and two board appearances, project and relevant team totals count that task once each, not three or two times. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-12 | C | C (DEC-10 risk and issue record, D-05 and CON-01 by DEC-05, PUB-01 by DEC-02): Given a separate risk/issue record, updating its status does not move a task or affect task counts. Appending a progress update preserves earlier entries. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-13 | C | C (DEC-04): Given a new task, it starts To Do and can have no assignee. An authorised user can reopen Done or choose any destination when the task leaves Blocked. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |

Note (2026-12-02, DEC-17): AT-09 and AT-10 still verify the reloaded state. AT-62 verifies that the same changes also reach open boards within about 1 second.

### 5.4 Access and identity tests

AT-14–AT-24, AT-38, AT-39, AT-41 and AT-43 are in 03-access-control, with the access-control test boundary. New access tests for custom fields (AC-23–AC-26) and live events (AC-27) are AT-70 onward in 03-access-control. Access tests for the RAG rating and manual card order are AT-91–AT-92 in 03-access-control (added 2026-12-02, DEC-22, DEC-23). Access tests for the independent review, including AC-28 (authority inside the write transaction) and AC-29 (client purge), are AT-100–AT-111 in 03-access-control. The test for the RAG history audience is there (added 2026-12-02, R-004, R-009, R-014; range revised 2026-12-02, N-013). Refer to the index in 5.2.

### 5.5 Lifecycle, reliability and delivery checks

| ID | Basis | Given / action / expected result |
| :---- | :---: | :---- |
| AT-25 | C / P | P (the P archive-a-project row of D-04): Given a project with active and individually archived tasks, archiving the project removes all its tasks from active boards/counts. C (D-04 and LIF-02 by DEC-04, DEC-10): Task workflow and individual archive flags do not change. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (the P archive-a-project row of D-04, and D-06)". D-06 is C (DEC-37.3). |
| AT-26 | C | C (LIF-02 and D-04 by DEC-04): Given an archived project, restoring a task alone does not return it to active boards. Restoring the project returns only tasks whose own archive flags are clear. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-27 | C | C (AC-13, AC-14): Given archived work, owner/administrator can restore a project and contributors/administrators with task access can restore tasks. Viewers cannot write. Archive state does not broaden visibility. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "C / P". |
| AT-28 | C | C (D-05 and CON-01 by DEC-05): Given two editors of the same revision, after one saves, the other's stale write is rejected with a reload message. The first edit is not silently lost and no partial changes are committed. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P". |
| AT-29 | C / P | C (AC-09, CO-01 and AC-27 rule 10 by DEC-31.4): Given a hidden comment, ordinary responses retain a placeholder without its body. The retained original is available to administrators. P (the task comment row of the 01-work-management data model, P): The record shows the moderation actor and time. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P", and the text said "The retained original is available to administrators, with moderation actor/time." |
| AT-30 | C / P / O | C (OPS-02 and SES-01 by DEC-09, DEC-31.3): Given the agreed deployment policy, user offboarding revokes application sessions within that policy. P / O (the P local sign-out, restart and restore rehearsal rules in 04-non-functional-and-operations): Sign-out revokes application sessions within that policy. A service restart preserves business records, and a backup restore is demonstrated. (revised 2026-12-04, DEC-31) Superseded by DEC-31: basis "P / O", and the text said "Given the agreed deployment policy, sign-out and user offboarding revoke application sessions within that policy." |

The quality requirements that these checks support are in 04-non-functional-and-operations, with their C, P and O parts. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The proposed quality requirements that these checks support are in 04-non-functional-and-operations." Superseded by DEC-31: "with their C and P parts".

### 5.6 Additional acceptance scenarios

Each check marks its C and P parts. Apply a P part only when its proposal is adopted. These checks supplement AT-01 to AT-30 and do not represent tests already run on an application. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Apply these checks when the corresponding proposals are adopted. They supplement AT-01 to AT-30 and do not represent tests already run on an application."

**AT-31  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". C (DEC-11, SC-08, 04-non-functional-and-operations, section 2): Complete project/task/comment/status journeys on the supported screen sizes, with keyboard and simple-pointer alternatives. Evaluate applicable WCAG 2.2 A and AA criteria.

P (the UX-01 checklist item in 01-work-management, section 12, R-051): Added: include live updates from another user in the manual keyboard, pointer and screen-reader sessions. Examine the live announcements during a drag and during an edit. (revised 2026-12-02, R-051)

C (DEC-11, DEC-17, 04-non-functional-and-operations, section 6.1): Live announcements must not move focus or interrupt the user's input. (revised 2026-12-04, DEC-31) Superseded by DEC-31: this sentence was in the P paragraph above as "Live announcements must not move focus or interrupt the user's input (UX-01)."

C (DEC-47.7): The supported screen sizes and the evaluation of WCAG 2.2 A and AA criteria are final in Increment 7. The Increment 2 part of AT-31 is: (added 2026-12-11, DEC-47.7)

- the project, task and status journeys, with keyboard and simple-pointer alternatives
- the narrow view with the KX-09 column selector (DEC-47.8)
- the C rule that live announcements do not move focus or interrupt the user's input
- the P manual sessions with live updates, in the packet 033 record.

The comment journey waits for comments in Increment 3.

**AT-32  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". C (DEC-11, DEC-14, FIX-02): Do tests on the representative workload dataset (04-non-functional-and-operations, Operating targets and recovery) with 30 active users total across contributors and viewers. Use realistic reads/writes and large/restricted boards. Verify response targets. P (the definition of an active user, 00-overview, glossary): Idle sessions do not count as active load. C (DEC-11): Added: use the performance mix in AT-131, which includes dashboards and on-screen reports. (revised 2026-12-02, R-042)

**AT-33  C / P.** P: A second operator deploys from the runbook. Restarts/replacement preserve records and configuration. C: Use is permitted from the organisational network/VPN and denied from outside, even for an assigned Okta user.

**AT-34  C / P.** C: Verify at most 24 elapsed hours of data loss, and recovery within four supported business hours. P (the P restore rehearsal in 04-non-functional-and-operations, section 5.1): Restore cleanly. Examine data/timestamps. C (DEC-28.5, SES-01 by DEC-09): Invalidate restored sessions and reconcile later access changes before the service opens again. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Restore cleanly. Examine data/timestamps, invalidate restored sessions and reconcile later access changes before the service opens again."

C detail (DEC-28.5, DEC-29.6): OPS-03 (04-non-functional-and-operations) defines the reconciliation. AT-127 and AT-128 are the tests for it. (revised 2026-12-02, R-012, R-033, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

**AT-35  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Verify idle/absolute session limits, sign-out scope and denial after local suspension." C (SES-01 and OPS-02 by DEC-09): Verify idle/absolute session limits and denial after local suspension. P (the P local sign-out rule in 04-non-functional-and-operations, section 1.3): Verify the sign-out scope. C (SES-01 by DEC-09): Background refresh does not keep an inactive session alive.

**AT-36  P.** Rehearse a versioned application update and its rollback or recovery path, including database-migration compatibility.

**AT-37  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Do a check of field boundaries, Unicode input and pagination." P (the P parts of 01-work-management, section 12.1): Do a check of field boundaries and Unicode input. No text is silently truncated. C (KX-01 by DEC-03, POL-01 by DEC-07): Do a check of pagination. Complete counts remain correct and hidden records remain hidden.

The field boundaries are in 01-work-management (validation and field limits). AT-55 verifies custom field value limits.

### 5.7 Development handover

**AT-40  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "can start the local environment and run the relevant checks from the repository instructions." C (LOCAL-02 by DEC-06): A developer unfamiliar with the original AI sessions can start the local environment. P (DEV-02, a development handover practice): The developer can run the relevant checks from the repository instructions.

### 5.8 Development and reporting acceptance

C criteria verify the selected reporting scope. P criteria verify proposed implementation details if adopted. These supplement AT-01 to AT-41 and describe future verification, not tests already run on an application.

**AT-42  C / P.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". C (TK-01, TK-03, DB-05 by DEC-10): A task with three assignees appears on its project and team boards. Each relevant report counts one task. A project involving two teams appears once in the portfolio total. P (DB-06): Summed team project counts are not presented as a distinct total.

**AT-44  C.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "C / P", and the last part had the marker "P". C: Standard filters affect the selected report population. Both PDF options and CSV include all matching permitted records across pages. C (RP-07 and CR-01 by DEC-07, EX-01, RP-03 by DEC-08): With unchanged data and permissions, cards, charts, tables and exports reconcile. A role/grant change refreshes results. Generation and download enforce the requester's current scope.

**AT-45  C / P.** C: A target of today is not past target. Missing dates and missing written updates stay distinct. Task or grant edits do not refresh a written update. P (the P part of M-07): Preserve zero-task handling. C (DEC-10): Apply the agreed reporting timezone and elapsed-time interpretation. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Preserve zero-task handling and apply the agreed reporting timezone and elapsed-time interpretation."

**AT-46  C.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". C (LIF-02 and D-04 by DEC-04, DB-05 by DEC-10, the 02-reporting archived records row): Archive/restore obeys the independent project/task rules and does not count as task completion. Team/project moves affect the next current report without duplicating tasks. Archived reports show current retained records, not the records as they stood on the archive date. C (D-06, DEC-37.3): The parent/child archive truth table D-06 (01-work-management) defines the expected rows and counts. AT-121 is the test for each combination. (revised 2026-12-02, R-048) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P", and the D-06 sentence had the marker "P (D-06, a scope-note ID)".

**AT-47  C.** The system shows no calculated health rating or score. The manual RAG rating (DEC-22) and the five attention indicators are shown separately and are never combined. Preserve manually maintained project status. Completed, Cancelled and archived projects receive no attention flags, even if their targets or updates otherwise qualify. (revised 2026-12-02, DEC-22)

Superseded in part by DEC-22: "Use existing project information without an overall health rating or score. Preserve manually maintained project status and five separate attention indicators. Completed, Cancelled and archived projects receive no attention flags, even if their targets or updates would otherwise qualify."

**AT-48  C.** Reporting exposes current position only: no prior-state selector, period comparisons, completion trends or duration analytics. Existing comments and permitted project-update records remain governed by their existing access and retention requirements.

**AT-49  C / P.** C: Users can generate Summary or Detailed PDFs and download CSVs on demand. Summary labels the latest-update extract and date. Detailed contains the full applicable latest update and unresolved risk/issue text, including content longer than one page. C (RP-03 by DEC-08, DEC-11): Verify permitted content and keyboard/narrow-screen use. P (the P parts of RP-02 and RP-05): Verify readable files and visible refresh errors. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Verify permitted content, readable files, keyboard/narrow-screen use and visible refresh errors."

**AT-50  C.** Provide portfolio, project and team dashboards and the portfolio status, project summary, risks/issues and team-work reports under the agreed roles. Standard filters are available. Saved personal view management and scheduled reporting are outside the first release.

### 5.9 Acceptance scenarios for the selected reporting rules

**AT-51  C.** C: Support exactly the five agreed manual lifecycle labels. Task completion and attention indicators do not set project status. C (DEC-04, DEC-31.1): Initial status Planned is the creation default (01-work-management, PR-02). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "C / P", and the text said "Initial status Planned remains a proposed creation default."

**AT-52  C.** C: Exercise targets today, day +29 and day +30. Also exercise missing updates, overlapping flags, several blocked tasks and every lifecycle/archive state. A missing update is never also stale, consistent with confirmed M-05 (02-reporting). C (M-05 by DEC-10): Under elapsed-time ageing, verify exactly 14 days versus just older. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "C / P", and this sentence had the marker "P".

**AT-53  C.** Provide count cards, current-state bar charts, attention lists and sortable tables. Accessible chart equivalents show the same permitted counts. Viewer drill-through never exposes tasks or boards. No trend or health-score output appears.

### 5.10 Configurable fields (new, DEC-16)

These tests verify CF-01–CF-14 in 01-work-management. C (DEC-16, DEC-31.4): A test part is C where its source rule is C. AT-54 and AT-56–AT-61 are C. AT-55 is C / P, because its no-silent-truncation check has a P source (01-work-management, section 12.1). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "They are all P, because they are tests of proposed detail rules. These tests also verify the confirmed parts (CF-01–CF-03)." Permission deny cases are in 03-access-control (AT-70 onward). Use the FIX-01 custom field data.

**AT-54  C. Tiers and record types (CF-01, CF-02, CF-04).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given an administrator, they create an organisation field for each record type: project, task and risk/issue.
- Given the administrator reads the records, each active organisation field must appear on every record of its target type, in every project. It must not appear on records of another type. (revised 2026-12-02, R-047)
- Given the owner of project P1 (a contributor), they create a project custom field on tasks and a project custom field on risks/issues of P1. (revised 2026-12-02, R-047)
- Each project custom field must appear only on records of P1. It must not appear on records of another project. (revised 2026-12-02, R-047)
- The system must reject an attempt to create a project custom field that targets the project record.
- Each new field must receive a generated key. The key must not change when the label, help text or display order changes.
- The system must reject an attempt to change a field key.

**AT-55  C / P. Field type validation and value limits (CF-03, CF-08, CF-11).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- For each of the nine field types, saving a valid value must succeed, and the saved value must read back unchanged.
- Text must accept 500 characters and reject 501. Long text must accept 10,000 characters and reject 10,001.
- URL must accept an http or https URL of 2,000 characters. It must reject 2,001 characters and any other scheme, for example `javascript:` or `ftp:`.
- Number must accept ±10^15 and values with 6 decimal places. It must reject values outside ±10^15 and values with 7 decimal places.
- Date must accept a valid date and reject an invalid date.
- Single-select must accept one active option only. Multi-select must accept only active options of that field.
- Person must accept only enabled users. The person picker must list only enabled users.
- Checkbox must accept only true and false.
- The system must store text that contains HTML as plain text and show it escaped.
- P (the P paragraph of 01-work-management, section 12.1): The system must not silently truncate a rejected value. The error must name the field.
- Given a stored person value for a user who is later suspended, the value must stay stored and must show the person as inactive.

**AT-56  C. Optional and required fields, and display (CF-05, CF-06).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given organisation task fields and project custom fields on tasks, quick task creation (KX-06) must succeed with only the fields that KX-06 requires.
- Given an organisation project field marked "required when created", the system must reject an attempt to create a project without a value. The same applies to a risk/issue field.
- Projects created before the field became required must stay valid and readable.
- At the next edit of such a project, the save must require a value for the field.
- An organisation task field with "show on cards" on must show on cards of project and team boards. With the setting off, it must not show on cards.
- On a project board, project custom fields that the owner selects must show on cards. Other project custom fields must not show on cards.
- Team boards must show organisation fields only.
- Task detail must always show all active project custom fields of the task's project.

**AT-57  C. Retire and restore (CF-09).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given a field with stored values, retiring it must hide it from forms, cards, board filters and new reports.
- The stored values must stay in the database unchanged.
- API operations must not hard-delete a field definition.
- Restoring the field must show it again with the same values.
- The administrator must be able to restore an organisation field. The project owner must be able to restore a project custom field.

**AT-58  C. Type changes and select-option changes (CF-10).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- The conversions text → long text, single-select → multi-select, number → text and date → text must succeed and keep every stored value.
- The system must reject every other type change with a message that a new field is necessary.
- Renaming a select option must show the new label everywhere the option is used. Stored values must not change.
- Removing an option that has values must require a mapping to another option or to empty.
- A background job must apply the mapping to all affected records in one database transaction (CF-10). A read during the job must show either all old values or all new values, never a mix. Each changed record must receive exactly one activity event. (revised 2026-12-02, R-027)
- After the job ends, records must not hold the removed option.

**AT-59  C. Definition limits (CF-11).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- The system must reject the 51st active organisation field for one record type.
- The system must reject the 31st active project custom field for one project.
- The system must reject the 101st option of one select field.
- Retired fields must not count toward the active-field limits.
- The system must reject a restore of a retired field when the active limit is already reached.

**AT-60  C. Activity and audit (CF-12).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- A change to a custom field value on a task must add a task activity event (ACT-01) with the before and after values.
- A change to a long text field value must add an edit event without the old text.
- A select-option removal mapping must add one event per changed record (see AT-58).
- Creating, changing, retiring, restoring and promoting a definition must add an administrator audit entry.

**AT-61  C. Board filters, search and promotion (CF-13, CF-14).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Board filters must offer organisation fields of type single-select, multi-select, person, checkbox, date (as a range) and number (as a range).
- Board filters must not offer text, long text or URL fields.
- A project board must also offer that project's fields of the filterable types. A team board must not offer project custom fields.
- The system must compute filtered column counts before pagination.
- A search (FND-01) for text that exists only in a custom field value must not return the record.
- Given a project custom field with values, an administrator promotes it to an organisation field. All stored values must stay unchanged.
- Given the promoted field is a single-select field on tasks, after promotion it must be available in organisation board filters and in the Team work report filters (02-reporting, RCF-07, see AT-67 and AT-124). (revised 2026-12-02, R-028)
- Given a promoted text field on tasks, board filters and report filters must not offer it. It must still appear in task detail and as a `cf_` column in the Team work CSV. (added 2026-12-02, R-028)
- Superseded: "After promotion, the field must be available in organisation board filters and in report filters (see AT-67)."

### 5.11 Real-time updates (new, DEC-17)

These tests verify RT-01–RT-07 in 01-work-management. C (DEC-17, DEC-29.1, DEC-31.4): A test part is C where its source rule is C. AT-64–AT-66 are C. C (DEC-37.3): AT-62 and AT-63 are also C. The measurement method in this section (the live-update metric) and the AC-29 parts of RT-02, RT-03 and RT-07 are C. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "They are all P. RT-01 is confirmed, but the measurement method in this section is proposed." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "AT-62 and AT-63 are C / P. P: The measurement method in this section stays P (the live-update metric, a scope-note item of DEC-31.4). The AC-29 parts of RT-02, RT-03 and RT-07 also stay P." Live-event access tests (AC-27) are in 03-access-control (AT-70 onward). Use two signed-in contributors, A and B, unless the test says otherwise.

Live events carry only identifiers and a coarse change type, never field values (DEC-29). The client refetches the changed data through the normal API. After a reconnect, the client refetches its open views. There is no event replay. The tests that follow examine the visible result of this refetch. (added 2026-12-02, DEC-29)

**AT-62  C. Live board propagation and drag (RT-01, RT-02).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- Given A and B view the same project board, A moves a card. B must see the card in its new column within about 1 second, without a manual refresh.
- The same must apply to task creation, edits of card fields, assignment changes and archive. The same must apply to a team board and to an open task detail or project page.
- C (live-update metric, DEC-37.3): The pass measure is the live update delivery target in 04-non-functional-and-operations (Operating targets). AT-130 is the test for it. (revised 2026-12-02, R-041) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric, a scope-note item of DEC-31.4)".
- Superseded: "Proposed measure: at least 95% of changes appear on B's screen within 1 second of A's saved acknowledgement. Measure on the agreed LAN/VPN connection at the AT-32 workload."
- B's client must receive the new card data by a refetch through the normal API after the live event. The live event itself must hold no field values. The test for the event content is in 03-access-control (AC-27). (added 2026-12-02, DEC-29)
- Column counts on B's board must update in place.
- While B drags a card, A moves that card or other cards. B's dragged card must not move until B drops it. After the drop, the CON-01 rules decide whether B's move saves.
- Given a filter on B's board, A changes a task so that it no longer matches. The task must leave B's board with a short notice.
- B's board must show the connection indicator: Live, or Reconnecting with the time of the last update received.

**AT-63  C. Open editor change notice (RT-03).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- Given B has a task open in an editor with unsaved text, A changes the same task.
- B must see "Changed by A" and the new values.
- B's unsaved text must not be discarded or replaced. C (the RT-03 exceptions, AC-29, DEC-37.3): Exception: when B loses read access to the task, the client purge in 03-access-control, AC-29 applies. (revised 2026-12-02, R-014) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (the RT-03 exceptions, AC-29, a scope-note ID)".
- When B saves with the old revision, the CON-01 conflict rules must apply (see AT-28). B's unsaved text must still be available after the conflict message.

**AT-64  C. Live notifications and polling fallback (RT-04).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given B is signed in, A assigns B to a task and then comments on that task (NT-01). B's notifications and unread count must update without a manual refresh.
- Given B's live connection is blocked, the client must poll for notifications at most every 60 seconds.
- While the connection is blocked, a new notification must appear for B within one polling interval.
- When the live connection returns, live delivery must resume. The client must refetch the notification list and the unread count. A notification must not appear twice. (revised 2026-12-02, DEC-29)

**AT-65  C. Reconnect refetch (RT-07).** (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given B's board and an open task detail lose their connection while A makes changes, the client must refetch both open views after it reconnects. B's board and task detail must then match the saved state.
- The test must repeat with a long outage and with many changes. The result must be the same. The server must not replay missed events.
- Superseded by DEC-29: "Given B's board loses its connection for a short time while A makes changes, the client must apply the missed events after it reconnects. B's board must then match the saved state. Given B misses more events than the replay limit in ARCHITECTURE.md (Real-time collaboration), the client must reload the board. B's board must then match the saved state."
- No presence ("who is viewing") must show, because presence is not in the first release.

**AT-66  C. Live traffic, idle session and dashboards (RT-05, RT-06).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given B leaves a live board open with no user action, A keeps making changes that B receives.
- B's session must still reach its idle deadline (SES-01, 04-non-functional-and-operations). The system must reject the next protected request after the deadline.
- Received events, heartbeats and notification polling must not refresh the idle clock.
- Refetches that the client makes because of a live event or a reconnect are background requests. They must not refresh the idle clock. (added 2026-12-02, DEC-29)
- Given B views a dashboard or report, A changes a task in its population. The dashboard values must not change live.
- The dashboard must not show a "new changes" hint (RP-08 withdrawn, DEC-28). After B selects Refresh or reloads the page, the values must show the current position (DASH-02, RP-05, CR-01 in 02-reporting). (revised 2026-12-02, R-016, DEC-28)
- Superseded by DEC-28: "The dashboard can show 'New changes available — Refresh'. After B selects Refresh, the values must show the current position."

### 5.12 Custom fields in reporting (new, DEC-16)

These tests verify RCF-01–RCF-06 in 02-reporting. C (DEC-16, DEC-31.4): AT-67–AT-69 are C. They check only the C parts of RCF-01–RCF-06. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "They are all P." The tests for viewer exclusion of "Contributors only" fields, and for the disclosure revision for field changes, are in 03-access-control (AT-70 onward).

**AT-67  C. Report filters and grouping (RCF-01, RCF-02).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Standard report filters (DB-05, FL-01) must offer active organisation fields on projects and organisation risk/issue fields of the filterable types.
- Team report filters must offer organisation task fields of the filterable types.
- Retired fields must not appear as filters.
- A filter on a custom field must change cards, charts, tables and exports together, and they must reconcile (AT-44).
- Given an organisation single-select project field, the portfolio dashboard and the portfolio status report must group by it.
- Group counts must be distinct project counts. Every matching project must appear in exactly one group, including projects with no value.

**AT-68  C. Custom fields in CSV and PDF (RCF-03, RCF-04).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given an administrator generates the report, a CSV must contain the standard keys first. Then it must contain one `cf_<key>` column per active organisation field of the report's record type, in display order. (revised 2026-12-02, R-047)
- CSV values must use these formats:
  - select = option label
  - multi-select and person = a JSON array (person as `{user_id, name}`)
  - checkbox `true` or `false`
  - date `YYYY-MM-DD`
  - number as plain digits
  - empty = blank.
- Project custom fields must appear in the CSV only under an explicit one-project scope: a project filter that selects exactly one project (02-reporting, RCF-03). AT-138 is the test for results that happen to contain one project. (revised 2026-12-02, R-029)
- Retired fields must not appear in the CSV.
- Fields marked "Contributors only" must not appear for a Portfolio viewer. The test for this is in 03-access-control (AT-70 onward). (added 2026-12-02, R-047)
- A Summary PDF must show only the organisation fields marked "show in summary".
- A Detailed PDF must show all active organisation fields of the record type. It must also show project custom fields under an explicit one-project scope (RCF-03). (revised 2026-12-02, R-029)
- Long text values of 10,000 characters must appear complete in the Detailed PDF and the CSV.

**AT-69  C. No attention flags from custom fields (RCF-05, RCF-06).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given a custom date field with a past date, the project must receive no attention flag from it. The field must not count as a target date.
- The five confirmed indicators (DASH-08) must stay the only attention flags.
- Given an administrator field named "RAG status", the system must not calculate, combine or highlight it. Reports must show it like any other field.
- The built-in manual RAG rating is the official rating (RCF-06 revised, DEC-22). It must not create an attention flag. AT-94 is the test for it. (revised 2026-12-02, DEC-22)
- Superseded by DEC-22, which closes OI-02: "RCF-06 is subject to OI-02 (see 07-decision-register). If OI-02 rejects such fields, replace this part of the test."

### 5.13 RAG rating, card order, board sort, display IDs and custom field data (new, DEC-21–DEC-24, DEC-26)

These tests verify PR-02 and PR-05, KX-04 (revised), KX-10, KX-11, CF-15, KX-02 and FND-01 in 01-work-management, and the RAG reporting rules in 02-reporting. C (DEC-31.4): AT-95–AT-99 are C. C (DEC-62.11): AT-93 is C. AT-94 is C / P. Its P parts are the test parts whose source rule is P (07-decision-register, section 5.10). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "They are all P." (revised 2026-12-29, DEC-62) Superseded by DEC-62.11: "AT-93 and AT-94 are C / P. Their P parts are the test parts whose source rule is P (07-decision-register, section 5.10)." Access deny cases are AT-91 and AT-92 in 03-access-control. Use the FIX-01 RAG, card order and custom field data. (added 2026-12-02)

**AT-93  C. RAG set, change history and reason rules (PR-02, PR-05, DEC-22).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-29, DEC-62) Superseded by DEC-62.11: the marker was "C / P".
- C (DEC-62.11, the PR-02 RAG row): Given a new project created without a RAG rating, its RAG must be Not rated. (revised 2026-12-29, DEC-62) Superseded by DEC-62.11: the marker was "P (the P part of the PR-02 RAG row)".
- Given the project owner, they set RAG to Amber with a reason. The project must show Amber with the reason, who set it and when.
- The system must reject a RAG set or change without a reason, or with a blank reason.
- C (DEC-62.11, the PR-02 RAG row): The system must accept a reason of 500 characters. It must reject a reason of 501 characters without truncation. (revised 2026-12-29, DEC-62) Superseded by DEC-62.11: the marker was "P (the P part of the PR-02 RAG row)".
- Each change must add a new project history entry with value, reason, actor and time. Earlier entries must stay unchanged. The latest entry must be the current RAG.
- Changing RAG must not change lifecycle status, priority or dates. Changing tasks must not change RAG.
- Given a Completed or a Cancelled project, it must keep its last RAG. The owner must still be able to change it.
- Given an archived project, the system must reject a RAG set or change by the owner and by an administrator. This applies through the UI and by direct API request. After the project is restored, the owner must be able to change it. (added 2026-12-02, R-045, DEC-27)
- Given a rated project, the owner returns it to Not rated with a reason. The project must show Not rated. A new history entry must hold Not rated, the reason, the actor and the time. The system must reject a return to Not rated without a reason. (added 2026-12-02, R-045, DEC-27)
- RAG must show as text and colour together, never colour alone.

**AT-94  C / P. RAG in filters, dashboards, CSV and PDFs (DEC-22, M-09).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Standard report filters (DB-05, FL-01) must offer Red, Amber, Green and Not rated. A RAG filter must change cards, charts, tables and exports together, and they must reconcile (AT-44).
- The portfolio and project dashboards must show the current RAG with its reason and date.
- M-09 must count distinct permitted projects by current RAG, including Not rated. The counts must stay separate from the attention indicators and must not be combined with them.
- RAG must never create an attention flag. A Red project with no indicator condition must have no attention flag.
- C (DEC-22, DEC-27): The portfolio status CSV and the project summary CSV must contain the RAG rating and its reason. P (the P part of the 02-reporting section 9 `rag` field mapping): They must contain `rag`, `rag_reason`, `rag_set_at` (UTC ISO) and `rag_set_by` after `priority`. `rag` must be `red`, `amber` or `green`, or blank when not rated. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The portfolio status CSV and the project summary CSV must contain `rag`, `rag_reason`, `rag_set_at` (UTC ISO) and `rag_set_by` after `priority`."
- The Summary PDF and the Detailed PDF must show RAG and its reason.

**AT-95  C. Manual reorder and per-board order (KX-04 revised, KX-10, DEC-23).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given a project task that is also on a team board, reordering it on the project board must not change the team board order. Reordering it on the team board must not change the project board order.
- A new task must appear at the bottom of To Do on every board where it appears.
- A drag to another column must place the card at the drop position on the board where the drag happened. On the other board where the task appears, the card must go to the bottom of the destination column (DEC-27). Do the test with a drag on a project board and with a drag on a team board. (revised 2026-12-02, R-045)
- The non-drag Move to control must place the card at the bottom of the destination column.
- Comments, edits and assignee changes must not change a card's position.
- Given a task that leaves a board and later returns (team change, project-link change or restore), it must appear at the bottom of its column on that board.
- Every order must stay the same after a reload.

**AT-96  C. Non-drag reorder, concurrent reorders and live propagation (KX-10, RT-01).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- The card menu actions Move up, Move down, Move to top and Move to bottom must operate with the keyboard only. They must also operate with a simple tap.
- Move to top and Move to bottom must operate on the whole column, including cards that are not loaded yet.
- Given A and B reorder cards in the same column at the same moment, both requests must succeed. The last write must set the final position.
- A reorder must not conflict with a detail edit of the same task. It must not be recorded in task activity. (revised 2026-12-02, R-021)
- Each reorder request names the board and the column that the user saw (KX-10). Given B moved the task to another column first, A's reorder must not change the order of any other column. The system must reject the reorder, and A must see a reload notice. (added 2026-12-02, R-021)
- Superseded: "A reorder must not conflict with a detail edit or a workflow move of the same task."
- Given another user viewing the same board, the new order must appear within about 1 second without a manual refresh.
- Given an active board filter, a reorder must place the card relative to its visible neighbours.

**AT-97  C. Board Sort by (KX-11, CF-15, DEC-24).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Sort by must offer manual order (default), task ID, title, time entered the current column and last updated. It must also offer every active sortable custom field available on that board, including fields that are not shown on cards (DEC-27). Team boards must offer organisation fields only. (revised 2026-12-02, R-045)
- For each sortable type, ascending and descending sorts must obey CF-15:
  - text and URL case-insensitive
  - number
  - date
  - checkbox (unchecked first in ascending order)
  - single-select by the field's option order (not alphabetically)
  - person by display name.
- Given a person field with several people on a card, the sort must use the alphabetically first display name among the selected people (DEC-27). (added 2026-12-02, R-045)
- Long text and multi-select fields must not be offered.
- Empty values must always be last, in both directions.
- With unchanged data, the sort must apply within each column and across paging, with no card missing or repeated. (revised 2026-12-02, R-022)
- While a sort is active, drag-to-reorder within a column must be off and the board must say so. A move of a card to another column must still be possible. AT-139 is the test for the non-drag actions and the cross-column placement while sorted. (revised 2026-12-02, R-024)
- Clearing the sort must return the manual order unchanged.
- The sort must stay in the page address and in the return-to-board state (KX-07). It must not be saved for the user. A new visit to the board must show the manual order.
- Report tables, dashboards, My tasks and search must not offer sorting by custom fields.

**AT-98  C. Display IDs (KX-02, FND-01, DEC-26).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Each new task must receive a display ID such as `T-1042` from a sequence. IDs must be unique and must never change, including after a project-link move or a team change.
- Cards and task detail must show the display ID.
- Search for an exact display ID must return that task. Search for an ID prefix must return the matching tasks.
- Search by ID must return only tasks the user can read (AC-21).
- Each new project must receive a display ID with the prefix `P-`, and each new risk/issue a display ID with the prefix `RI-` (DEC-27). The uniqueness and no-change checks earlier in this test must apply to them. (revised 2026-12-02, R-045)
- Superseded by DEC-27: "If the architecture proposal for project and risk/issue prefixes is adopted, the same checks apply to them."
- AT-137 is the test for the search matching rules and the CSV identifier. (added 2026-12-02, R-049)
- Result (2026-12-09): the search parts of AT-98 pass in Increment 2. Packet 037 (PR #66) built global search. Its API tests (`api/tests/test_search_api.py`) show three results. An exact display ID returns that task. A prefix returns the matching tasks. Search by ID returns only tasks that the user can read. (added 2026-12-09, packet 037)

**AT-99  C. Custom fields used as due date, priority and labels (DEC-21).** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given task custom fields "Due date" (date), "Priority" (single-select) and "Labels" (multi-select), users can set all three and filter by all three. (revised 2026-12-02, R-046)
- Users can sort a board by "Due date" and by "Priority". "Labels" must not appear in Sort by, because multi-select fields are not sortable (CF-15). (added 2026-12-02, R-046)
- Superseded: "Given task custom fields 'Due date' (date), 'Priority' (single-select) and 'Labels' (multi-select), users can set, filter and sort by them like any other custom field."
- A past, today or near "Due date" must create no attention flag, no deadline reminder and no notification.
- A change to "Priority" or "Labels" must create no notification.
- The system must not treat these fields as the built-in task due date, task priority or labels. Reports must not count them as target dates (RCF-05).

### 5.14 Independent review rules and DEC-28 (new, 2026-12-02)

These tests verify the rules that the independent review added or revised in 01-work-management, 02-reporting and 04-non-functional-and-operations, and the DEC-28 decisions. C (DEC-31.4): The tests in this section are C, except the P parts that 07-decision-register, section 5.10, lists. AT-120, AT-123, AT-124, AT-127–AT-130, AT-134 and AT-139 are C. AT-121, AT-122, AT-125, AT-126, AT-131–AT-133 and AT-136–AT-138 are C / P. C (DEC-37.3): The parts that waited for a scope-note ID are C. AT-135 is not adopted (DEC-31.3). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "They are all P. The DEC-28 outcomes are confirmed (C), but the test methods in this section are proposed." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "AT-128, AT-134 and AT-139 are C. AT-120–AT-127, AT-129–AT-133 and AT-136–AT-138 are C / P." Access tests for AC-28, AC-29 and the other access findings are AT-100–AT-111 in 03-access-control (range revised 2026-12-02, N-013). Use the FIX-01 data unless a test names FIX-02. (added 2026-12-02, R-044, DEC-28)

**AT-120  C. Action-by-state matrix (LIF-03).** (added 2026-12-02, R-026) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- C (LIF-01, LIF-02, DEC-04): every check of an action and state pair that LIF-01 or LIF-02 decide. C (LIF-03, DEC-37.3): every check of the other pairs. Each bullet that follows applies to each pair. (added 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (LIF-03, a scope-note ID)".
- C (LIF-03, DEC-37.3): Use every action row and every state column of the LIF-03 matrix in 01-work-management. Do a test of each pair. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (LIF-03)".
- Given an action that LIF-03 allows in a state, an actor with the authority in 03-access-control must be able to do it.
- Given an action that LIF-03 blocks in a state, the UI must not offer it. The system must reject a direct API request for it, and data must not change.
- The pairs must include normal edits, manual reorder, comment edits and moderation, bulk actions, custom field definition changes and restore.
- A worker job that changes a record must obey the same matrix as a direct request, for example option removal mapping (CF-10).

**AT-121  C / P. Parent/child archive truth table (D-06).** (added 2026-12-02, R-048) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (D-06, DEC-37.3): Use every row of the D-06 table: each combination of parent project archive flag and task archive flag, including operational tasks. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06, a scope-note ID)".
- C (D-06, DEC-37.3): For each row, do a check of the three archive scopes: Unarchived only, Include archived and Archived only. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (D-06, DEC-37.3): Do a check of active boards, the archived view, My tasks, search, dashboards, on-screen reports, CSV and both PDFs. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (D-06, DEC-37.3): Counts, rows, attention flags, CSV rows and PDF entries must match the D-06 outcome. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (DEC-10, 02-reporting FL-01, AT-44): Counts, rows and downloads of one view or output must use the same set of records. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P (D-06)", and this sentence was part of the bullet before it.
- C (D-06, DEC-37.3): Each task must show the label in the D-06 table (Archived, Project archived, or both). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (D-06, DEC-37.3): Include archived must add archived records to the unarchived records. It must not select archived records only. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (D-06, DEC-37.3): Active boards must always use Unarchived only. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)".
- C (DEC-10, 02-reporting, section 9.2 and the `archived` field mapping): The lifecycle status filter must not change the archive outcome. The archive mode must not change the lifecycle status shown (02-reporting).
- C (DEC-10, 02-reporting, section 9.2): `filters_json` must record the selected archive mode. P (CR-01, the P FL-01 archive paragraph): The report metadata must also record it. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "`filters_json` and the report metadata must record the selected archive mode (CR-01)."
- C (LIF-02, DEC-04): Archive and restore must not count as task completion (AT-46).

**AT-122  C / P. Person-field cardinality and picker (CF-16, DEC-28).** (added 2026-12-02, R-030) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given a person field set to single, saving one person must succeed. The system must reject a value with two people.
- Given a person field set to multiple, saving 20 people must succeed. The system must reject a value with 21 people. Use the dedicated person-field fixture with at least 21 eligible people (section 4, FIX-01). (revised 2026-12-02, N-021)
- The person picker must show name and team only. Examine the API response and the screen. They must not contain an email address.
- C (CF-16, DEC-37.3): A value must not hold the same person twice. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (CF-16, a scope-note ID)".
- C (CF-08, DEC-28.3): The picker must list only enabled users (CF-08). A picker response must hold no email. C (CF-16, DEC-37.3): A picker response must hold only the user ID, the name and the person's team names. It must hold no role, account state or project membership. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "A picker response must hold only the user ID, the name and the person's team names. It must hold no email, role, account state or project membership." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last two sentences was "P (CF-16)".
- C (CF-16, CF-10, DEC-31.4): A change from single to multiple must succeed and keep the values. The system must reject a change from multiple to single. C (CF-16, DEC-37.3): The rejection message must state that a new field is necessary (CF-10). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The system must reject a change from multiple to single with a message that a new field is necessary (CF-10)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P (CF-16)".
- P (the P paragraph of 01-work-management, section 12.1): The system must not silently truncate a rejected value (AT-55).

**AT-123  C. Custom values on a project move (CF-17, DEC-28).** (added 2026-12-02, R-007) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- Given a task in project P1 with values in P1's project custom fields, an authorised user moves it to project P2.
- C (CF-17, DEC-37.3): Before the move, the move preview must state that the move will remove these values. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (CF-17, a scope-note ID)".
- After the move, the task must hold no values of P1's project custom fields. Its organisation field values must stay unchanged.
- C (CF-17, DEC-37.3): Task activity must record that the values were removed. C (DEC-28.1, AC-25 rule 23): The activity entry must not show the removed values. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Task activity must record that the values were removed, without the removed values." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (CF-17)".
- Task detail, the API, board filters, CSV and PDF output must not show the removed values to any reader of P2.
- The administrator audit must hold the removed values.
- Given an administrator then promotes P1's field to an organisation field, the moved task must still have no value in it. The removed values must never show in P2.
- Moving the task back to P1 must not restore the removed values.
- A move to no project (operational work) must also remove the values.

**AT-124  C. Report and field-type filter matrix (RCF-07).** (added 2026-12-02, R-028) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- C (RCF-07, DEC-37.3): For each report or dashboard and each field type in RCF-07 (02-reporting), the filters must offer the field only where the matrix says "Filter". C (RCF-01, DB-05, DEC-31.4): The matrix cells that RCF-01 decides are C. Organisation project fields are filters in the portfolio dashboard and the portfolio status report. Organisation risk/issue fields are filters in the risks and issues report. Organisation task fields are filters in the team dashboard and the team work report. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (RCF-07, a scope-note ID)".
- Each offered filter must use the filter form in RCF-07:
  - C (RCF-01, FL-01, DEC-10): options with OR
  - C (RCF-01): any-match for multi-select and person
  - C (RCF-01, RCF-03): true or false
  - C (RCF-01, FL-01, DEC-10): inclusive date ranges. C (RCF-07, DEC-37.3): inclusive number ranges. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "inclusive date and number ranges". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "inclusive number ranges" was "P (RCF-07)".
- C (RCF-07, DEC-37.3): The system must reject a direct request that uses a field that the matrix does not offer for that report. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RCF-07)".
- Text, long text and URL fields must not be offered as filters. They must still appear in CSV and PDF (RCF-03, RCF-04).
- Project custom fields must never be offered as report filters.
- C (CF-14, RCF-01, DEC-31.4): Given a promoted field, it must obey the C parts of this test by its record type and field type (see AT-61). C (RCF-07, DEC-37.3): It must obey the matrix cells that only RCF-07 decides. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Given a promoted field, it must obey the matrix by its record type and field type (see AT-61)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P (RCF-07)".

**AT-125  C / P. Supported export maximum (EX-02, DEC-28).** (added 2026-12-02, R-011) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Run load tests for each report and each mode (Summary PDF, Detailed PDF and CSV). Use the FIX-02 export workloads: maximum-width rows, maximum-length text and skewed data.
- P (EX-02, the recorded maximum values come from the Increment 6 load tests): Record the agreed maximum for each report and mode in 02-reporting, EX-02, with the test evidence. C (DEC-08): This is the third export milestone in section 2.1: supported maxima from the Increment 6 tests, before the release. (revised 2026-12-02, N-019) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the second sentence had the marker "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (EX-02, a scope-note ID)". The EX-02 rule is C (DEC-37.3). The recorded values stay P.
- A request at the maximum must produce the complete file. It must contain every matching permitted record and the complete Detailed text (EX-01, RP-02).
- The system must refuse a request over the maximum before generation. It must not create a job or a file.
- C (DEC-28.2): The refusal message must suggest narrower filters. C (EX-02, DEC-37.3): It must name the report and mode and state the supported maximum. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The refusal message must name the report and mode, state the supported maximum and suggest narrower filters." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P (EX-02)".
- Given a generation failure at or under the maximum, the job must end with an error message and no file. A failed job must never be shown as a complete file.
- A request must never produce a partial, truncated, sampled or first-pages file.

**AT-126  C / P. CSV formula escaping (RP-09).** (added 2026-12-02, R-034) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (RP-09, DEC-37.3): Use the FIX-01 text values that start with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09, a scope-note ID)".
- C (RP-09, DEC-37.3): Export every CSV mapping. Do a check of every text column, including titles, names, RAG reasons, option labels, custom text values, `filters_json` and JSON array cells. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09)".
- C (RP-09, DEC-37.3): Each such text cell must start with one added apostrophe. C (RCF-03, CF-11, DEC-10, DEC-31.5, 02-reporting, section 9.2): Canonical IDs (UUIDv7), counts, booleans, dates, timestamps and number custom fields are typed columns. They must not be escaped. A negative number must stay unescaped. P (R-049 and the `rag` field mapping, P parts of 02-reporting): Display IDs (`task_display_id`) and `rag` must not be escaped. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Typed columns (IDs, display IDs, counts, booleans, dates, timestamps, `rag` and number custom fields) must not be escaped." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (RP-09)".
- P (the supported spreadsheet clients, a value that RP-09 does not record yet): Open each CSV in every supported spreadsheet client recorded in RP-09. A formula must not run. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09)".
- C (RP-09, DEC-37.3): Read each CSV with a reference CSV parser. Removing one leading apostrophe must give the original value. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09)".
- C (RCF-03, DEC-10, 02-reporting, section 9.2): Apart from an added apostrophe, the full text must stay unchanged. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P (RP-09)", and the text said "Apart from that apostrophe, the full text must stay unchanged."
- C (RP-09, DEC-37.3): Screen and PDF outputs must show the original value without the apostrophe. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (RP-09)".

**AT-127  C. Restore reconciliation and access replay (OPS-03, DEC-28).** (added 2026-12-02, R-012) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- Take a backup. After it, suspend a user, reactivate another, lower a role, remove a project grant and remove a team membership.
- Restore to the backup point.
- Before reopening, the development operational lead must replay the access-administration events after the recovery point from the off-host security log.
- After reopening, every access change must have its post-backup effect. The suspended user must not sign in. The other users must not read what they lost.
- Every restored session must be invalid. Every user must sign in again through Okta.
- C (OPS-03, DEC-37.3): Given the security log cannot be read, the service must stay closed. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (OPS-03, a scope-note ID)".
- C (OPS-03, DEC-37.3): The runbook must record each step, who did it and when. C (DEC-28.5): The whole restore, including the replay, must finish within the confirmed RTO (AT-34). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the second sentence had the marker "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first sentence was "P (OPS-03)".

**AT-128  C. Display-ID sequence after a restore (OPS-03).** (added 2026-12-02, R-033) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". DEC-29.6 decides each check.
- Given a user saw a display ID such as `T-1042` after the recovery point, restore to that recovery point.
- The service writes the high-water mark of each display-ID sequence to the off-host security log every hour (OPS-03, DEC-29). Make sure that the log holds a mark for each sequence. (added 2026-12-02, R-033, DEC-29)
- Before reopening, each display-ID sequence (tasks `T-`, projects `P-`, risks/issues `RI-`) must be set to its last logged mark plus 1,000. (revised 2026-12-02, R-033, DEC-29)
- Superseded by DEC-29: "Before reopening, each display-ID sequence (tasks `T-`, projects `P-`, risks/issues `RI-`) must advance by 1,000."
- After reopening, a new task, a new project and a new risk/issue must each receive a display ID that no user saw before the restore.

**AT-129  C. Telemetry and log redaction (OPS-04).** (added 2026-12-02, R-039) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- C (OPS-04, DEC-37.3): Send synthetic sensitive values through board and report filters in URLs, an OIDC sign-in callback, custom field values, comments and request bodies. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (OPS-04, a scope-note ID)".
- C (DEC-09, ARCHITECTURE.md, section 4.3, SES-01 implementation, item 10): Examine the reverse-proxy access log and the application logs. C (OPS-04, DEC-37.3): Also examine tracing and error reports, including error breadcrumbs. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Examine the reverse-proxy access log, the application logs, tracing and error reports, including error breadcrumbs." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P (OPS-04)".
- C (OPS-04, DEC-37.3): A record must not contain a synthetic value. The system must record request paths without the query string. It must never record the OIDC callback query string. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (OPS-04)".
- C (DEC-09, SES-01 implementation, items 1 and 10): A record must not contain CSRF tokens or the session cookie. C (OPS-04, DEC-37.3): A record must not contain request or response bodies, other cookie data or authorization headers. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "A record must not contain request or response bodies, cookies, authorization headers or CSRF tokens." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last sentence was "P (OPS-04)".
- Responses with authenticated data must tell the browser and proxies not to store them.
- Run the check in staging with the production-style ingress.

**AT-130  C. Live-update metric (RT-01).** (added 2026-12-02, R-041) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P".
- C (DEC-17, RT-01): Changes must appear for other viewers within about one second. C (live-update metric, DEC-37.3): Measure the live update delivery target in 04-non-functional-and-operations (Operating targets). That row is the only pass criterion. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the last two sentences was "P (live-update metric, a scope-note item of DEC-31.4)".
- C (live-update metric, DEC-37.3): Start at the saved acknowledgement in A's browser. End at the visible update in B's browser. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)".
- C (live-update metric, DEC-37.3): The sample must include changes on project boards, team boards, task detail and project pages, and changes that affect two boards. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)".
- C (live-update metric, DEC-37.3): Run the measurement at the AT-32 workload, with an export running and with client reconnects. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)". C (DEC-47.5): the part "with an export running" runs in Increment 6, when exports exist. (added 2026-12-11, DEC-47.5)
- C (live-update metric, DEC-37.3): A change that never appears counts as a miss over one second. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)".
- C (live-update metric, DEC-37.3): A paint in B's browser before the saved acknowledgement in A's browser counts as 0 ms. A delayed save must not shorten the interval. (revised 2026-12-02, N-011) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)".
- C (DEC-11, the write response row in 04-non-functional-and-operations): The write response target measures the save itself. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P (live-update metric)", and this sentence was part of the bullet before it.
- Superseded (N-011): "A late saved acknowledgement must not shorten the measured time."
- C (live-update metric, DEC-37.3): Record component timings, such as commit to send, as diagnostics only. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (live-update metric)".

**AT-131  C / P. Performance mix with dashboards and reports.** (added 2026-12-02, R-042) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (FIX-02, DEC-14): Use the FIX-02 scale profile with 30 mixed active users (AT-32). P (00-overview, glossary): the definition of an active user for this measurement. (revised 2026-12-04, DEC-31)
- The mix must include project-list, task-detail, initial board, search and My tasks loads. It must also include portfolio dashboard and on-screen report loads, custom field sorts and range filters, deep pages and skewed data, with an export running.
- Each load type must meet the page and board response target in 04-non-functional-and-operations.
- Record browser-visible latency, database query plans for the slowest queries and resource headroom.
- Record the measurement that justifies each added index.

**AT-132  C / P. One API replica and deploy downtime (DEC-28).** (added 2026-12-02, R-043) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- The production deployment must run one API replica (DEC-28). (revised 2026-12-02, N-018)
- Record the container count and the worker process count separately. Both must match ARCHITECTURE.md, section 12.1, including the queue and clean-up topology. (added 2026-12-02, N-018) The parts are: (revised 2026-12-04, DEC-31)
  - C (DEC-31.5, DEC-30.2, ARCHITECTURE.md, section 12.1): no database container and no message-service container.
  - C (DEC-28.6, ARCHITECTURE.md, section 6.7): one API process serves all WebSocket connections.
  - C (DEC-06, DEC-31.1): no Dex container in production, because Dex is for development only (LOCAL-01).
  - C (JOB-01, DEC-08): one separate export worker service, on the same image, with one render at a time.
  - C (JOB-01, JOB-03, DEC-08, DEC-29.2): the export worker serves only the `exports` queue. Export file expiry runs as a periodic job on the `default` queue.
  - P (ARCHITECTURE.md, section 12.1): the `proxy` and `worker` container counts.
  - P (the Procrastinate library and the render subprocess design of ARCHITECTURE.md, section 7.6, stay P): the Procrastinate worker process counts and the sandboxed render subprocess. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P (the Procrastinate library and JOB-05 stay P)".
  - P (ARCHITECTURE.md, section 12.1, `worker` row): the rest of the queue and clean-up topology, for example the outbox relay.
- Superseded (N-018): "The production deployment must run one API replica and one worker."
- Rehearse a deploy outside working hours. Record the downtime.
- P (no C rule or selected DEC decides this message): During the downtime, the UI must show that the service is not available. P (the P restart rule in 04-non-functional-and-operations, section 2, and the P part of AT-33): The service must not lose saved data.
- After the deploy, open boards must reconnect and match the saved state (RT-07).
- P (the P part of AT-33, AT-36 and the P definition of working hours): The runbook must state the deploy window (AT-33, AT-36).

**AT-133  C / P. Start-up catch-up after a restart (OPS-01 note).** (added 2026-12-02, R-040) (revised 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (JOB-03, DEC-08, DEC-29.2): After a restart of the worker or the API, the overdue export file expiry must run at startup. P (OPS-01 note, ARCHITECTURE.md, section 7.2, R-040): The other overdue cleanup and the access-change work must run at startup. This work is the outbox and session-purge catch-up. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "After a restart of the worker or the API, overdue cleanup and access-change work must run at startup." C (DEC-45.10, DEC-45.17): Until the ADR-0008 worker exists, the API process runs this catch-up at start-up and then every hour. The outbox purge deletes rows older than 24 hours. (revised 2026-12-08, DEC-45) C (DEC-47.5): the overdue export file expiry at start-up passes in Increment 6, when exports exist. (added 2026-12-11, DEC-47.5)

Superseded by DEC-30 (DEC-30.2 drops Redis, so the steps for operation without Redis no longer apply). The test read:

- "AT-133 P. Operation without Redis (OPS-01 note)."
- "Stop Redis while A and B use a board."
- "Pages, writes, reports and exports must stay available. The readiness check must still pass."
- "B's board must show Reconnecting with the time of the last update received (RT-02). Notifications must use the polling fallback (RT-04)."
- "Background jobs must continue or fail with a recorded error."
- "When Redis returns, live updates must resume, and B's board must match the saved state (RT-07)."
- "After a restart of Redis, the worker or the API, overdue cleanup and access-change work must run at startup."

**AT-134  C. Session idle tolerance and several tabs (SES-01).** (added 2026-12-02, R-035) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- A user action just before the idle deadline must extend the session.
- With no user action, the session must not end before the full idle period passes. It must end no later than 30 seconds after the full idle period (04-non-functional-and-operations, SES-01). Do tests with throttled user actions and with both clocks. (revised 2026-12-02, N-010)
- Superseded (N-010): "With no user action, the session must end no earlier than 30 seconds before the full idle period and no later than the idle deadline."
- Concurrent requests at a deadline must not extend a session that has already expired.
- A request to a background route must not extend the session, even when it carries the user-action marker.
- Given a user has two tabs on one session, a user action in either tab must extend the session for both. Background traffic in either tab must not.
- After expiry, every tab must require sign-in again.

**AT-135  Not adopted (DEC-31.3). Automatic leaver handling, if selected (OPS-02).** (added 2026-12-02, R-013) (revised 2026-12-02, DEC-31) Superseded by DEC-31: the marker was "P". DEC-31.3 does not adopt the OPS-02 automation option, so this test does not run.
- Run this test only if the OPS-02 automation option is selected (OI-04).
- Unassign a user from the application directly while the Okta account stays active. Repeat with an unassignment through a group.
- In both cases the job must suspend the local profile. Sessions and live connections must end, and the next protected request must fail.
- The job must find a deprovisioned user and must read every page of results.
- Given Okta is unavailable or a run fails, the job must alert the operator and make no change from partial results.

**AT-136  C / P. Usability checklist and optimistic feedback (UX-01).** (added 2026-12-02, R-051) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Complete the UX-01 usability checklist (01-work-management) for the first usable slice and the board journeys. Record each item as passed or failed, with evidence. The items are: (revised 2026-12-04, DEC-31)
  - C (KX-07, KX-09, DEC-03): the items for the write-action states and for distinct empty, no-match, loading-failure and denied states
  - P (01-work-management, section 12, R-051): the moderated core journeys, the accessibility sessions with live updates and the design-system item.
- P (01-work-management, section 12, R-051): Measure the optimistic feedback target on the actions and devices that UX-01 names.
- Pending feedback must look different from a saved confirmation. A failed save must replace pending feedback with the failure state.
- C (DEC-47.7): The packet 033 record holds the Increment 2 part of this checklist. That part is the items above for the first usable slice and the board journeys. The record marks each of these items as passed or failed, with evidence. (added 2026-12-11, DEC-47.7)

**AT-137  C / P. Display-ID lookup and CSV identifier (FND-01, DEC-28).** (added 2026-12-02, R-049, R-032) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Search with `T-1042`, `t-1042` and `T-104`. The results must hold task display IDs only, exact match first. Repeat with a `P-` term for projects only.
- Search with a number alone. The results must include task and project display numbers and title or name matches, in the FND-01 order.
- Search must treat a term with the `RI-` prefix as ordinary text. Risks/issues must not appear in search.
- A canonical ID must not operate as a search term.
- A search or direct lookup for a display ID that does not exist, and for one the user cannot read, must give the same response.
- A response must not show sequence positions or how many numbers were issued. AR-01 accepts only the inference from visible display IDs (07-decision-register).
- C (DEC-10, 02-reporting): The Team work CSV must contain `task_id` with the canonical ID. P (R-049, the P part of the 02-reporting team work field mapping): It must also contain `task_display_id` with the readable display ID. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The Team work CSV must contain `task_display_id` with the readable display ID, and `task_id` with the canonical ID (02-reporting)."
- A Portfolio viewer must never receive `task_display_id` (the test for the denial is in 03-access-control).
- Result (2026-12-09): the search part of AT-137 passes in Increment 2. Packet 037 (PR #66) built global search. Its tests cover the search bullets of this test (`api/tests/test_search_api.py` and `api/tests/test_search_terms.py`). For the bullet on sequence positions, the test checks the fields of one response with no next-page cursor. No test inspects the content of a cursor. The two CSV bullets wait for Increment 6. (added 2026-12-09, packet 037)

**AT-138  C / P. Explicit one-project scope in CSV and PDF (RCF-03, RCF-04).** (added 2026-12-02, R-029) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Use a report with a project filter that selects exactly one project that the user can read. The CSV and the Detailed PDF must include that project's custom fields.
- Given a report without a project filter whose results happen to contain one project, the CSV and the Detailed PDF must not include project custom fields.
- Given an explicit one-project scope with no matching records, the CSV must be header-only, with the same header as when records match.
- C (RCF-03, RCF-04, DEC-31.4): Examine headers and field definitions, not only values. P (CR-01): Also examine the report metadata. No selected DEC adopts CR-01. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Examine headers, field definitions and report metadata, not only values."
- A Team work row for an operational task must never carry project custom field columns.

**AT-139  C. Reorder actions and cross-column drops while sorted (KX-10, KX-11).** (added 2026-12-02, R-024) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Given an active Sort by on a project board, Move up, Move down, Move to top and Move to bottom must be off.
- A drag to another column must place the card at the bottom of the destination column on that board. Move to must do the same.
- On the other board where the task appears, the card must go to the bottom of the destination column (DEC-27).
- Clearing the sort must show the manual order, with the moved card at the bottom of its new column.
- Repeat the test on a team board.

### 5.15 Increment 3 items without an earlier parent test (new, DEC-55)

C (DEC-55.2): These tests are parent aliases for items of the Increment 3 row of section 2.3 and of DECs that no earlier acceptance test names. They are C. Their planned increment is 3. Each test takes its text only from the Increment 3 row and from the DECs that it names. A later catalogue round derives their child cases (TEST-01). The Increment 3 cases can use the access fixture with the rows of each test (DEC-55.5). (added 2026-12-25, DEC-55)

C (DEC-56): DEC-56 adds rules from NT-01, BK-01, BK-02, AC-02, AC-08, AC-17, ON-02 and the KX-07 return test to AT-140, AT-141, AT-143 and AT-144. Each added bullet names its source. (added 2026-12-26, DEC-56)

C (DEC-58): DEC-58 adds to AT-141 the meaning of the non-disclosing errors and the rule for a selected task that does not change. It applies the DEC-56.5 bullet of AT-144 to both boards. Each added bullet names its source. (added 2026-12-26, DEC-58)

C (DEC-59): DEC-59.3 adds to AT-141 the preview of a bulk change. The added bullet names its source. (added 2026-12-26, DEC-59)

**AT-140  C. Status-change notifications (NT-01, DEC-42.3).** (added 2026-12-25, DEC-55.2) (revised 2026-12-26, DEC-56.1)
- C (DEC-42.3): A workflow-state change of a task notifies the current assignees of the task. The Increment 3 row names this as "comment/status notification completion".
- C (Increment 3 row): Selected notifications respect current access. A current assignee who cannot read the task gets no notification.
- AT-64 holds the comment notification part of DEC-42.3 ("2 (comment notifications in 3)").
- C (NT-01, DEC-56.1): The notification omits the actor. An assignee who changes the workflow state gets no notification of that change. (added 2026-12-26, DEC-56.1)

**AT-141  C. Bulk assignee replacement and team change (BK-01, DEC-52.5, DEC-52.6).** (added 2026-12-25, DEC-55.2) (revised 2026-12-26, DEC-56.2) (revised 2026-12-26, DEC-58.1, DEC-58.3) (revised 2026-12-26, DEC-59.3)
- C (DEC-52.6): A bulk assignee replacement replaces person X with person Y on each selected task. The other assignees stay.
- C (DEC-52.6): A bulk assignee replacement can remove X instead. The other assignees stay.
- C (DEC-52.5): A bulk team change changes the responsible team of each selected task.
- C (DEC-53.1): LIF-03 refuses the bulk team change of a task of a Completed, Cancelled or archived project, for every role.
- Bulk archive of Done tasks is not part of this test. It comes in Increment 4 (DEC-52.5).
- AT-106 holds the bulk team change under a concurrent revocation.
- C (BK-01, DEC-56.2): A bulk action takes at most 100 explicit selected task IDs. (added 2026-12-26, DEC-56.2)
- C (BK-01, DEC-56.2): Before confirmation, the service shows the action, the selected count and the resulting team or assignees. (added 2026-12-26, DEC-56.2)
- C (BK-02, DEC-56.2): The service rechecks current visibility, per-action permission, destination eligibility, lifecycle and revision for every selected task within one atomic transaction. (added 2026-12-26, DEC-56.2)
- C (BK-02, DEC-56.2): One stale, denied or invalid item prevents the whole batch. (added 2026-12-26, DEC-56.2)
- C (BK-02, DEC-56.2): The errors are non-disclosing. (added 2026-12-26, DEC-56.2)
- C (BK-02, DEC-58.1): In a bulk change, a task that the user cannot read gets the same answer as a task ID that does not exist. (added 2026-12-26, DEC-58.1)
- C (BK-01, BK-02, DEC-59.3): The rule above also applies to the preview of a bulk change. A preview that includes a task that the user cannot read gets the same answer as for a task ID that does not exist. (added 2026-12-26, DEC-59.3)
- C (BK-02, DEC-56.2): The service commits one activity event for each changed task. (added 2026-12-26, DEC-56.2)
- C (BK-02, DEC-58.3): A selected task that does not change gets no activity event. (added 2026-12-26, DEC-58.3)
- C (BK-02, AC-08, DEC-56.2): BK-02 rechecks the per-action permission of each selected task. DEC-56.2 reads it as the permission of the single change. (added 2026-12-26, DEC-56.2)
- C (AC-08, DEC-56.2): "Any Contributor/administrator who can view the task can edit it or change workflow state, regardless of assignment or team." (added 2026-12-26, DEC-56.2)
- C (AC-08, AC-15, AC-17, AC-19, DEC-56.2): "The project-link exception in AC-15 overrides ordinary task editing. The lifecycle rules in AC-19 (C / P) and the operational transfer rules in AC-17 (C) also apply." (added 2026-12-26, DEC-56.2)
- C (AC-17, DEC-56.2): "Creating or re-teaming operational work requires destination-team membership or administrator authority. Newly selected operational assignees must be enabled eligible members of that team." (added 2026-12-26, DEC-56.2)
- C (AC-02, DEC-56.2): The service refuses the whole batch for a Portfolio viewer. AC-02 gives a Portfolio viewer "No business-data writes". `test_viewer_forbidden` checks the refusal on main. (added 2026-12-26, DEC-56.2)

**AT-142  C. Team retirement checklist (DEC-41.1, DEC-53.1).** (added 2026-12-25, DEC-55.2)
- C (DEC-41.1): The service refuses to retire a team while the team has outstanding work (`409 team_has_outstanding_work`).
- C (DEC-53.1): A task blocks the retirement of its team when all four conditions are true. Its responsible team is the team. It is not archived. Its state is not Done. It has no project, or its project is not archived and is Planned, Active or On Hold.
- C (DEC-41.1, DEC-53.1): The administrator moves these tasks to another team with the bulk team change (BK-02), or finishes them. Then no outstanding work blocks the retirement.
- C (DEC-53.1): The outstanding-tasks list of the retirement checklist shows only the tasks that block retirement.
- C (DEC-53.1): A task of a Completed, Cancelled or archived project does not block retirement. It keeps the retired team as history. The retirement does not change the task.
- C (DEC-53.1): An operational task and a task of an Open project still block the retirement.
- C (DEC-53.1): A project that reopens after the retirement makes its tasks count again.

**AT-143  C. Owner and assignee handover support (ON-02, ON-03, DEC-52.9).** (added 2026-12-25, DEC-55.2) (revised 2026-12-26, DEC-56.3, DEC-56.4)
- C (Increment 3 row): Inactive ownership/assignment cases pass.
- C (DEC-56.3): The next three bullets give the whole content of the bullet above: the card flag, the board filter value and the administrator list. It adds no case of its own. (added 2026-12-26, DEC-56.3)
- C (DEC-52.9): A board card shows the `needs_active_assignee` flag when its task meets the condition of ON-03.
- C (DEC-52.9): The board filter offers the `needs_active_assignee` value.
- C (DEC-52.9): An administrator has a read-only list of projects with an inactive owner.
- C (DEC-52.9, DEC-56.3): Only an administrator can read this list. Other roles cannot read it. (added 2026-12-26, DEC-56.3)
- C (ON-02, DEC-56.4): Eligibility means an unsuspended Contributor/administrator who can currently read the task, with team membership where required for operational work. (added 2026-12-26, DEC-56.4)
- C (ON-02, ON-03, DEC-56.4): A Portfolio viewer is not an eligible assignee. A task that is not Done and has only Portfolio viewers as assignees meets the condition of ON-03. (added 2026-12-26, DEC-56.4)
- C (ON-02, DEC-56.4): A project owner with the Portfolio viewer role is role-ineligible. The administrator list holds the project. (added 2026-12-26, DEC-56.4)
- C (DEC-52.9): Owner transfer stays in Increment 4 (AT-19).

**AT-144  C. KX-07 usable position on Back to board (KX-07, DEC-47.17, DEC-52.15).** (added 2026-12-25, DEC-55.2) (revised 2026-12-26, DEC-56.5) (revised 2026-12-26, DEC-58.2)
- C (DEC-47.17): Back to board restores the usable position of KX-07, that is the scroll position and the loaded pages.
- C (DEC-52.15): A session-bound memory store in the tab holds the loaded counts, the anchor card IDs and the scroll offset.
- C (DEC-52.15): The history state keeps only its C content (DEC-29.5, AC-29 rule 10).
- C (DEC-52.15): A reload loses the position.
- C (DEC-56.5): When the anchor card has left the board, Back to board scrolls the page to the stored scroll offset. (added 2026-12-26, DEC-56.5)
- C (DEC-56.5, DEC-58.2): The bullet above applies to the project board and to the team board. (added 2026-12-26, DEC-58.2)

**AT-145  C. Custom fields in the task create form (KX-06, CF-05, DEC-52.11).** (added 2026-12-25, DEC-55.2)
- C (DEC-52.11): The create form shows the custom fields of tasks in a "More fields" section. The section is closed by default.
- C (DEC-52.11): No custom field is a required input. The required inputs of KX-06 do not change: title and responsible team, and on a team board the Project or Operational choice.
- C (DEC-52.11): Quick creation with the KX-06 inputs alone works. The AT-56 named check stays.
- C (DEC-52.11): The section shows only the task fields that the creator can write.
- C (DEC-52.11): Project custom fields appear after the user selects a project.

## 6. Changes from specification v1.11

### 6.1 Content moved here

| Content | v1.11 location |
| :---- | :---- |
| GATE-I2 and the seven-increment sequence | §12 "Proposed implementation sequence and decision gate" |
| GATE-I2 wording, GATE-I2.P and the export approval paragraph | §37 (gate paragraphs only. The High findings, decision register and deployment responsibilities are in 07-decision-register) |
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
| AT-47 | Superseded in part: no calculated rating. Manual RAG and five indicators shown separately | DEC-22 |
| AT-69 | OI-02 condition closed. RAG no-flag bullet added | DEC-22 |
| Section 5.2 index | AT-91–AT-92 (03-access-control) and AT-93–AT-99 added. AT-47 subject revised | DEC-22–DEC-24, DEC-26 |
| Sections 4–5 | "Project field" changed to "project custom field" for the second custom field tier. Meaning unchanged | Brief addendum 2 |
| Version 0.3 | Header and section 1 updated for DEC-27, DEC-28, AR-01 and the independent review | DEC-28 |
| Section 2.1 export paragraph | Prerequisites for capacity numbers named. Feasibility evidence separated from production budgets. Export maximum from load tests before the Increment 6 release | R-055, R-011, DEC-28 |
| Increments 1–7 | SES-01 values stay proposed until DEC-09. Live parts mapped to the increments that deliver them. New rules and tests AT-120–AT-139 added to the increments | R-044, R-007, R-011, R-012, R-016, R-024, R-026, R-027, R-028, R-029, R-030, R-033, R-034, R-035, R-039, R-040, R-041, R-042, R-043, R-048, R-049, R-051, DEC-28 |
| FIX-01 | Person fields single and multiple, tasks ready for a project move, archive-flag combinations and formula-leading text added | R-007, R-030, R-034, R-048 |
| FIX-02 | Field applicability derived from CF-02 and checked separately. Export load-test workloads added | R-011, R-042, R-047 |
| TEST-01 | AT-100–AT-139 and the new rule references added. Child cases mapped to the first increment with their feature and fixtures | R-044, DEC-28 |
| Section 5.2 index | AT-100–AT-139 added. AT-62 and AT-64 increments split | R-044 |
| Section 5.4 | AT-100–AT-119 in 03-access-control noted | R-004, R-009, R-014 |
| AT-31 | Live updates in the manual accessibility sessions | R-051 |
| AT-32 | Performance mix (AT-131) referenced | R-042 |
| AT-34 | OPS-03 and AT-127, AT-128 referenced | R-012, R-033, DEC-28 |
| AT-46 | D-06 and AT-121 referenced | R-048 |
| AT-54, AT-68 | Actors named. Negative checks added for other record types, other projects and "Contributors only" fields | R-047 |
| AT-58 | Option mapping in one transaction, no mixed reads | R-027 |
| AT-61 | Promotion case uses a filterable type and destination report. Display-only promoted field case added | R-028 |
| AT-62 | Measure refers to the live update delivery target and AT-130 | R-041 |
| AT-66 | Dashboard "new changes" hint removed | R-016, DEC-28 |
| AT-68 | Explicit one-project scope | R-029 |
| AT-93 | Archived RAG denial and return to Not rated added | R-045 |
| AT-95 | Other-board placement after a cross-column drag added | R-045 |
| AT-96 | Reorder against a concurrent workflow move: intended column, no change to another column | R-021 |
| AT-97 | Sortable fields not shown on cards, multi-person sort, paging guarantee for unchanged data and pointer to AT-139 | R-022, R-024, R-045 |
| AT-98 | `P-` and `RI-` prefixes no longer conditional | R-045, R-049 |
| AT-99 | Labels is not sortable | R-046 |
| Version 0.4 | Header and section 1 updated for DEC-29, OI-09, OI-10 and the re-check | DEC-29 |
| GATE-I2.P | Note on OI-09 and on the DEC-29 engineering items for the foundation spike | DEC-29 |
| Section 2.1 export paragraph | Three export milestones: design feasibility before Increment 2, resource budgets before Increment 6, supported maxima from Increment 6 tests before release | N-019 |
| Section 2.2 | DEC-09 approved before the Increment 1 session build. Live update delivery target approved before Increment 2, not Increment 7 | N-012 |
| Increments 1–7 | Increment 1 session values approved under DEC-09 first. AT-95 and AT-139 team-board parts moved to 3. AT-98 risk/issue part moved to 4. AT-61 report and CSV parts moved to 5 and 6. AT-133 report and export parts moved to 5 and 6. Increment 6 export files in PostgreSQL. Increment 7 container and process counts agree with the architecture | N-012, N-018, DEC-29 |
| TEST-01, sections 5.2, 5.4, 5.14 | Access test range corrected to AT-100–AT-111. AT-112–AT-119 not used | N-013 |
| FIX-01 | Dedicated person-field fixture with at least 21 eligible people | N-021 |
| Section 5.11, AT-62, AT-64, AT-65, AT-66 | Invalidation-only live events: refetch through the API, refetch of open views after reconnect, no replay. Refetches are background requests | DEC-29 |
| AT-63 | Unsaved text kept, except when the AC-29 purge applies | R-014 |
| AT-122 | 20 and 21 cases use the dedicated person-field fixture | N-021 |
| AT-125 | Linked to the third export milestone | N-019 |
| AT-128 | Hourly high-water mark. Sequences set to the last mark plus 1,000 | R-033, DEC-29 |
| AT-130 | Paint before acknowledgement counts as 0 ms. A delayed save does not shorten the interval | N-011 |
| AT-132 | Container and process counts recorded separately, as in the architecture | N-018 |
| AT-134 | Session ends up to 30 seconds late, never early | N-010 |
| Version 0.5 | Header and section 1 updated for DEC-30, OI-09 and OI-10 | DEC-30 |
| GATE-I2 (C) | Also names the High findings R-001–R-015, N-001, N-002, N-005, N-007, N-008 and N-017, with their closure rule. Old text kept in a "Superseded by DEC-30" note | DEC-30.1 |
| GATE-I2.P note | OI-09 closed by DEC-30.1. Old text kept | DEC-30.1 |
| Increments 1, 2, 5, 6, DEV-02 | Redis removed from the stack and the local stack. Operation without Redis removed. AT-133 parts in Increments 5 and 6 removed. Old text kept in "Superseded by DEC-30" notes | DEC-30.2 |
| AT-133, section 5.2 index | Operation without Redis superseded. The start-up catch-up check stays, in Increment 2. Old text kept | DEC-30.2 |
| Version 0.6 | Header and section 1 record DEC-31 | DEC-31 |
| Increments 1 and 7, DEV-01, DEV-02 | Shared central PostgreSQL 17 instance, testcontainers for tests, development-only credentials, OI-11 restore-test record before the pilot. Old text kept in "Superseded by DEC-31.5" notes | DEC-31.5 |
| AT-135 | Not adopted. Text kept | DEC-31.3 |
| Header, sections 1–5 | DEC-31 marker part 6 of 7. P to C where a selected DEC or a C rule decides the item: DEC-02–DEC-11, DEC-14 (increment plan, TEST-01, FIX-01–FIX-03, DOC-01), DEC-16, DEC-17, DEC-28, DEC-29 and DEC-31.4 (AT-93–AT-99, AT-120–AT-139). Tests outside the named scope are C where their source is C. A sentence inside a P bullet of a scope-note ID gets its own C marker where a C rule decides it, for example FL-01. Mixed items split into C and P parts. Parts that wait for a scope-note ID, a P source rule or ARCHITECTURE.md stay P. Old text kept in "Superseded by DEC-31" notes | DEC-31.1, DEC-31.2, DEC-31.4 |
| Section 5.5, AT-132 | DEC-31 consistency pass, after parts 1–7. Section 5.5: the pointer to 04-non-functional-and-operations names its C, P and O parts. AT-132: the reason of the P bullet names the Procrastinate library and the render subprocess design of ARCHITECTURE.md, section 7.6. JOB-05 is C / P. The marker does not change. Old text kept in a "Superseded by DEC-31" note | DEC-31.2 |
| Section 1 | The range of decisions in 07-decision-register is DEC-01–DEC-35. GATE-I2.P item 3 does not change. DEC-35 names the run for its second-developer part. Old text kept in a "Superseded by DEC-35" note | DEC-35 |
| Sections 1, 2.1 and 2.4 | Section 1: the range of decisions in 07-decision-register is DEC-01–DEC-36. Sections 2.1 and 2.4: new C notes. The demo slice (section 2.4 without its live part) can start before GATE-I2 passes. GATE-I2 and GATE-I2.P do not change, and they apply to every other part of Increment 2. No marker changes. Old text kept in a "Superseded by DEC-36" note | DEC-36 |
| Sections 1, 2.1, 2.2, 2.3, 4 and 5 | DEC-37 (2026-12-06). Section 1: the range of decisions is DEC-01–DEC-37. Section 2.1: the deferral sentence of GATE-I2.P is C (DEC-37.2). The rest of GATE-I2 and GATE-I2.P does not change. The display-ID sentence names packet 012 before the gate. A new note states that packets 012 and 013 count as Increment 2 delivery after the gate (DEC-37.16). Sections 2.2, 2.3, 4 and 5: the due gates and the parts that waited for a scope-note ID are C (DEC-37.3). AT-46, AT-62, AT-63, AT-120, AT-123, AT-124, AT-127, AT-129 and AT-130 are C. The recorded EX-02 maximum values, the AT-126 spreadsheet-client check and the other P sources stay P. Section 2.2: the LIF-03 part of note 9 is approved, and notes 8 and 12 stay P. Section 5.2: the index rows of the 03-access-control tests follow DEC-37.3, DEC-37.4 and DEC-37.8. Old text kept in "Superseded by DEC-37" notes | DEC-37 |
| Sections 1 and 3 | DEC-38 (2026-12-06). Section 1: the range of decisions is DEC-01–DEC-38. Section 3: a new C note after DEV-02. Playwright is the browser test tool, for local smoke tests only. AT-108 and the other acceptance tests do not change. No marker changes. Old text kept in a "Superseded by DEC-38" note | DEC-38 |
| Sections 1 and 3 | DEC-39 (2026-12-06). Section 1: the range of decisions is DEC-01–DEC-39. Section 3: the C note after DEV-02 says that the `E2E` workflow runs the smoke tests on push to `main` and on manual start, with Chromium only. The `E2E` job is not a required check. The manual clean-checkout run stays the GATE-I2 evidence (DEC-35). AT-108 and the other acceptance tests do not change. No marker changes. Old text kept in a "Superseded by DEC-39" note | DEC-39 |
| Section 1 | DEC-40 (2026-12-07). Section 1: the range of decisions is DEC-01–DEC-40. DEC-40 clarifies the KX-04 paging guarantees in 01-work-management. The acceptance tests do not change. No marker changes. Old text kept in a "Superseded by DEC-40" note | DEC-40 |
| Section 1 | DEC-41 (2026-12-07). Section 1: the range of decisions is DEC-01–DEC-41. DEC-41 records the packet 018 administration answers in 01-work-management and 03-access-control. The AT-111 downgrade step in 03-access-control is C (DEC-41.2). AT-111 stays C / P, so the acceptance test index does not change. No marker changes in this document. Old text kept in a "Superseded by DEC-41" note | DEC-41 |
| Section 1 | DEC-42 and DEC-43 (2026-12-07). Section 1: the range of decisions is DEC-01–DEC-43. DEC-42 records the scope of packet 019 inside Increment 2. Status-change and comment notifications stay in the Increment 3 row. DEC-43 records the retired-team task move in 01-work-management. The acceptance tests do not change. No marker changes. Old text kept in a "Superseded by DEC-42 and DEC-43" note | DEC-42, DEC-43 |
| Section 1 | DEC-44 (2026-12-08). Section 1: the range of decisions is DEC-01–DEC-44. DEC-44 records the scope and the behaviour of packet 024 inside Increment 2. Team board filters and custom field filters stay in the Increment 3 row. Archive inclusion in My tasks stays in the Increment 4 row. The acceptance tests do not change. No marker changes. Old text kept in a "Superseded by DEC-44" note | DEC-44 |
| Section 1 and AT-133 | DEC-45 (2026-12-08). Section 1: the range of decisions is DEC-01–DEC-45. AT-133: a C (DEC-45.10, DEC-45.17) sentence on the outbox and session-purge catch-up. The API process runs it at start-up and every hour until the ADR-0008 worker exists. The AT-133 marker stays C / P. The Increment 2 row of section 2.3 does not change (DEC-45.14). DEC-45.15 revises replacement gates in 07-decision-register. The acceptance test text does not change. Old text kept in a "Superseded by DEC-45" note | DEC-45 |
| Section 1, AT-98 and AT-137 | DEC-46 (2026-12-09). Section 1: the range of decisions is DEC-01–DEC-46. AT-98 and AT-137: a result note each. The search parts pass in Increment 2 (packet 037, PR #66). DEC-46 records the search decisions in 01-work-management, FND-01. It also records the operator-write rule for AC-25 rule 20. The acceptance test text does not change. The Increment 2 and Increment 4 rows of section 2.3 do not change. No marker changes. Old text kept in a "Superseded by DEC-46" note | DEC-46 |
| Sections 1, 2.3 and 5.2, AT-31, AT-130, AT-133 and AT-136 | DEC-47 (2026-12-11). Section 1: the range of decisions is DEC-01–DEC-47. Section 2.3: the export file expiry of the Increment 2 row and the AT-133 and AT-130 export parts pass in Increment 6 (DEC-47.5). Section 5.2: AT-06 is "2 (team board in 3)" (DEC-47.4). AT-130 and AT-133 show their export parts in Increment 6. AT-31: the screen sizes and the WCAG 2.2 evaluation are final in Increment 7 (DEC-47.7). AT-136: the packet 033 record holds the Increment 2 part of the UX-01 checklist. The acceptance test text does not change. No marker changes. Old text kept in "Superseded by DEC-47" notes | DEC-47 |
| Sections 1 and 2.3 | DEC-52 (2026-12-20). Section 1: the range of decisions is DEC-01–DEC-52. DEC-48–DEC-51 changed no text of this document. Section 2.3: the Increment 4 row names bulk archive of Done tasks (BK-01, DEC-52.5). The Increment 3 row does not change. The acceptance test text does not change. AT-56 keeps its named check (DEC-52.11). No marker changes. Old text kept in a "Superseded by DEC-52" note | DEC-52 |
| Section 5.2 | DEC-50 (2026-12-20), applied by packet 074. Section 5.2: each test of 03-access-control shows its planned increment (DEC-50.1). The AT-70–AT-90 and AT-100–AT-111 rows split into one row for each test. AT-130 shows its team board and two-board samples in Increment 3 and its project page sample in Increment 4 (DEC-50.3). AT-95 shows its comment and team-change parts in Increment 3 and its restore part in Increment 4 (DEC-50.4). AT-130.11–AT-130.13 and AT-95.12–AT-95.14 are not Increment 2 cases. Section 1 keeps DEC-01–DEC-52. The acceptance test text does not change. No marker changes. Old text kept in "Superseded by DEC-50.1", "Superseded by DEC-50.3" and "Superseded by DEC-50.4" notes | DEC-50.1, DEC-50.3, DEC-50.4 |
| Sections 1, 2.3, 4, 5.2 and 5.15 | DEC-55 (2026-12-25). Section 1: the range of decisions is DEC-01–DEC-55, and the tests of this document run to AT-145. Section 2.3: the Increment 3 row names AT-140–AT-145 (DEC-55.2). Section 4: TEST-01 names AT-140–AT-145 as parent aliases. Section 5.2: ten index entries name their later parts (DEC-55.1), and AT-140–AT-145 are added (DEC-55.2). Section 5.15: new, with AT-140–AT-145. The text of the other acceptance tests does not change. No marker changes. Old text kept in "Superseded by DEC-55" and "Superseded by DEC-55.1" notes | DEC-55 |
| Sections 1 and 5.15 | DEC-56 (2026-12-26). Section 1: the range of decisions is DEC-01–DEC-56. Section 5.15: a C (DEC-56) note. AT-140 states that the notification omits the actor (DEC-56.1). AT-141 states the BK-01 limit and summary, the BK-02 rules and the roles (DEC-56.2). AT-143 states the whole content of its first bullet and the administrator-only read (DEC-56.3). It also states the C eligibility meaning and the Portfolio viewer outcome (DEC-56.4). AT-144 states the anchor card that left the board (DEC-56.5). No existing bullet changes. The index does not change. No marker changes. Old text kept in a "Superseded by DEC-56" note | DEC-56 |
| Sections 1 and 2.1 | DEC-57 (2026-12-26). Section 1: the range of decisions is DEC-01–DEC-57. Section 2.1: a C (DEC-57.5) note after the DEC-37.16 note. It states that Increment 2 is accepted on 2026-12-26, with the deferrals of AT-137.12 and of the Firefox and Safari part of AT-136.11. The acceptance test text does not change. The index does not change. No marker changes. Old text kept in a "Superseded by DEC-57" note | DEC-57 |
| Sections 1 and 5.15 | DEC-58 (2026-12-26). Section 1: the range of decisions is DEC-01–DEC-58. Section 5.15: a C (DEC-58) note. AT-141 states the meaning of the non-disclosing errors (DEC-58.1). It also states that a selected task that does not change gets no activity event (DEC-58.3). AT-144 applies the DEC-56.5 bullet to both boards (DEC-58.2). No existing bullet changes. The index does not change. No marker changes. Old text kept in a "Superseded by DEC-58" note | DEC-58 |
| Sections 1, 2.1 and 5.15 | DEC-59 (2026-12-26). Section 1: the range of decisions is DEC-01–DEC-59. Section 2.1: a C (DEC-59.1, DEC-59.2) note after the DEC-57.5 note. It names the browsers of the AT-136.11 deferral and confirms the five open deferrals at Increment 2 acceptance. Section 5.15: a C (DEC-59) note. AT-141 states that the rule of DEC-58.1 also applies to the preview of a bulk change (DEC-59.3). No existing bullet changes. The index does not change. No marker changes. Old text kept in a "Superseded by DEC-59" note | DEC-59 |
| Sections 1 and 2.3 | DEC-60 (2026-12-28). Section 1: the range of decisions is DEC-01–DEC-60. Section 2.3: a C (DEC-60.6) note at the end of the Increment 3 row. It states that Increment 3 is accepted on 2026-12-28 on `ac06552`. The acceptance test text does not change. The index does not change. No marker changes. Old text kept in a "Superseded by DEC-60" note | DEC-60 |
| Sections 1, 2.2 and 5.2 | DEC-61 (2026-12-29). Section 1: the range of decisions is DEC-01–DEC-61. Section 2.2: the Increment 4 entry condition for PR-05 and the section 2.6 notes of 03-access-control is C (DEC-61.3). The condition is met. Section 5.2: the index basis of AT-92 is C (DEC-61.2). The acceptance test text does not change. Old text kept in "Superseded by DEC-61" and "Superseded by DEC-61.2" notes | DEC-61 |
| Sections 1, 2.3, 5.2 and 5.13 | DEC-62 (2026-12-29), the Increment 4 design answers. Section 1: the range of decisions is DEC-01–DEC-62. Section 2.3: a C (DEC-62.18) note at the end of the Increment 4 row names the approved plan of spec 147. Section 5.2: the index basis of AT-19 is C (DEC-62.3) and of AT-93 is C (DEC-62.11). Section 5.13: AT-93 and its two P bullets are C (DEC-62.11). The acceptance test text does not change. Old text kept in "Superseded by DEC-62", "Superseded by DEC-62.3" and "Superseded by DEC-62.11" notes | DEC-62 |

### 6.3 Added requirements

| ID / item | Subject | Decision |
| :---- | :---- | :---- |
| Section 2.2 | Proposed approval gates for RT, CF, RCF and AC-23–AC-27 rules | DEC-16, DEC-17, OI-05 |
| Section 5.2 | Acceptance test index with proposed increments | — |
| AT-54–AT-61 | Configurable field tests (P) | DEC-16 |
| AT-62–AT-66 | Real-time tests (P) | DEC-17 |
| AT-67–AT-69 | Field reporting tests (P) | DEC-16 |
| AT-93–AT-99 | RAG, manual card order, board sort, display ID and DEC-21 custom field tests (P) | DEC-21, DEC-22, DEC-23, DEC-24, DEC-26 |
| Section 2.1 milestones | Decision approval, foundation proof and feature acceptance as separate milestones (P) | R-044 |
| Section 2.2 gates | Approval gates for AC-28, AC-29, LIF-03, CF-16, CF-17, D-06, RCF-07, EX-02, RP-09, OPS-03, OPS-04 and the live update delivery target (P) | R-044, DEC-28 |
| AT-120–AT-139 | Tests for the independent review rules and DEC-28 (P), section 5.14 | R-007, R-011, R-012, R-013, R-024, R-026, R-028, R-029, R-030, R-032, R-033, R-034, R-035, R-039, R-040, R-041, R-042, R-043, R-048, R-049, R-051, DEC-28 |

### 6.4 STE-based (advisory) language pass, 2026-12-02

This pass changes the language only. It does not change scope, conditions, numbers, actors, exceptions, IDs, status markers, revision markers, headings or table columns. The result is STE-based (advisory). It is not STE-compliant.

- **Level and mode:** ASD-STE100 Issue 9, advisory level. The checker ran with `--mode descriptive`. Procedural blocks (test actions, runbook steps) were judged by hand against the 20-word limit.
- **Checker counts (`ste_check.py`, shared `--tn` list plus the added terms below):** before the pass, 133 errors and 240 review findings. After the pass, 5 errors and 135 review findings (counted without this section 6.4).
- **Remaining errors (accepted):** two are in the retained v1.11 decision-register quotation in section 2.1. One is in the quoted superseded AT-47 text. Two are semicolons inside revision markers (DEV-03 and section 5.4), which stay exactly as recorded.
- **Remaining review findings (accepted):** most are descriptive passive where the actor is unknown. The other findings are "-ing" forms used as nouns or technical names (02-reporting, grouping, mapping, staging), and "follow" and "see" in their approved meanings.
- **Added technical nouns (`--tn`):** RAG, card, fixture profile, person picker, display order, option, record, refetch.
- **Kept TN/TV words:** sign-out (replaces "logout", to agree with the document set), administrator (replaces "admin"), refetch, reorder, drag, drill-through, high-water mark, Sort by, Move to, and the shared list in the brief.
- **Deliberate deviations:** British spelling stays (organisation, authorisation, behaviour, colour), because the requester uses British English. Ordinary words that are not in the STE dictionary stay (for example "option", "existing", "about 1 second"), as the advisory level permits. Quoted superseded text, the retained v1.11 quotation and revision markers are not rewritten.
- **Structural changes:** semicolons removed, long sentences split, long paragraphs divided and perfect tenses removed. Long enumerations are now vertical lists (GATE-I2.P, DEC-18 scope boundary, FIX-02, AT-68, AT-97, AT-124). "Must be rejected" is now "the system must reject". "Test", "check" and "work" are nouns only.

Confirmed (C) statements changed by this pass. The approver must do a check of each one. The "Before" column quotes the source text:

| ID | Before | After |
| :---- | :---- | :---- |
| GATE-I2 | Report architecture is agreed early; full report templates and outputs are delivered in later increments. | Report architecture is agreed early. Full report templates and outputs are delivered in later increments. |
| AT-01 | Given an admitted contributor/admin, creating a project … | Given an admitted contributor/administrator, creating a project … |
| AT-08 | Another ordinary user cannot edit it; an admin may hide it while retaining it. | Another ordinary user cannot edit it. An administrator can hide it, and the comment stays retained. |
| AT-27 (C / P) | … owner/admin can restore a project and contributors/admins with task access can restore tasks. Viewers cannot write; archive state does not broaden visibility. | … owner/administrator can restore a project and contributors/administrators with task access can restore tasks. Viewers cannot write. Archive state does not broaden visibility. |
| AT-44 (C part) | Standard filters affect the selected report population; both PDF options and CSV include all matching permitted records across pages. | Standard filters affect the selected report population. Both PDF options and CSV include all matching permitted records across pages. |
| AT-45 (C part) | Missing dates and missing written updates stay distinct; task or grant edits do not refresh a written update. | Missing dates and missing written updates stay distinct. Task or grant edits do not refresh a written update. |
| AT-47 | … even if their targets or updates would otherwise qualify. | … even if their targets or updates otherwise qualify. |
| AT-47 (index subject, section 5.2) | No calculated health rating; RAG and five indicators separate (revised, DEC-22) | No calculated health rating. RAG and five indicators separate (revised, DEC-22) |
| AT-49 (C part) | Summary labels the latest-update extract and date; Detailed contains … | Summary labels the latest-update extract and date. Detailed contains … |
| AT-50 | Standard filters are available; saved personal view management and scheduled reporting are outside the first release. | Standard filters are available. Saved personal view management and scheduled reporting are outside the first release. |
| AT-52 (C part) | Exercise targets today, day +29 and day +30; missing updates; overlapping flags; several blocked tasks; and every lifecycle/archive state. | Exercise targets today, day +29 and day +30. Also exercise missing updates, overlapping flags, several blocked tasks and every lifecycle/archive state. |
| AT-53 | Viewer drill-through never exposes tasks or boards; no trend or health-score output appears. | Viewer drill-through never exposes tasks or boards. No trend or health-score output appears. |

Modals and meanings that the requester must examine:

- Section 2.1: "Later production inputs may remain Open" is read as a permission and changed to "can remain Open".
- AT-08 (C): "an admin may hide it" is read as a permission and changed to "can hide it".
- AT-13: "may be unassigned" is read as a permission and changed to "can have no assignee".
- AT-47 (C): "would otherwise qualify" is read as a condition and changed to "otherwise qualify".
- "No … may …" prohibitions in the tests (for example AT-55, AT-57, AT-64, AT-125, AT-129) are changed to "must not". "Neither may contain an email address" (AT-122) is changed to "They must not contain an email address".
- Tests in sections 5.10 to 5.14: where the source said "must be rejected", the new subject is "the system". The source gave no actor.
- AT-09: the sentence now names "a user" as the person who changes the status or adds the comment. The source gave no actor.
- AT-128: the "Given" premise is now a statement: "The service writes the high-water mark … every hour (OPS-03, DEC-29)." The test step is "Make sure that the log holds a mark for each sequence."
- Section 2.2: "must be approved before Increment N begins" is changed to "must have approval before Increment N begins". The approver is not named in the source, so no actor is added.
