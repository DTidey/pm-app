# Packet 148: DEC-62, the Increment 4 design answers

## 2026-12-29: numbering, markers and placement

- DEC-62 is the next free number. No "DEC-62" text existed before this packet. Section 5.41 follows section 5.40 (DEC-61).
- Form: DEC-52 (the Increment 3 design answers) is the model. DEC-62.1 to DEC-62.17 quote the option words. DEC-62.18 approves the plan and keeps every other New statement of spec 147 P.
- Build plan labels: the brief said I4-00 to I4-18. Spec 147 has I4-00 to I4-19 (I4-19 is the acceptance run). The records use the spec labels.
- AT-39: the cell keeps its text. A C (DEC-62.3) sentence marks the ownership transfer part C. The downgrade sentence and the historical references part stay P, because Decision 3 does not decide them.
- Section 12.1: Decision 11 names the risk/issue title and description only. The task title and the project and task description limits stay P. The rows split into a P part and a C part. "Lists show visible totals" stays P.
- PR-02: its only P parts were the RAG default and the reason limit. Both are C, so PR-02 is C. AT-93 follows, in the 06 index and in section 5.13.
- Decision 4: AC-12 gets a C sentence, because the answer places the visibility change under access management. AC-03 does not change.
- Decision 17: AC-24 rule 4 does not change under option A.
- ARCHITECTURE.md 4.5: spec 147 names `task.archive` and `task.restore` only. It names no action for the RAG, update, risk/issue and history routes. The section states their rules and leaves the names to the build packets.
- ARCHITECTURE.md 5.1: the `risk_issue.*` action names stay in the spec words ("created, edited, corrected, withdrawn and restored"). The spec gives no full names.
- 00-overview: its ranges stopped at DEC-47. The packet moves them to DEC-62 and adds a note that sections 5.27 to 5.40 of 07 hold DEC-48 to DEC-61.
- 03-access-control: its header and section 1 ranges stopped at DEC-33. The packet moves them to DEC-62.
- 01-work-management: its header range stays at DEC-33. The brief does not ask for it. The PR draft lists it as a follow-up.
- Tests: the two doc tests pin the DEC-61 ranges. Only the range strings change, as the brief allows.
- ARCHITECTURE.md 4.5: `tests/test_architecture_names.py` requires every dotted name of the action list block to exist in `Action`. `task.archive` and `task.restore` do not exist yet. Their design text is in a separate bullet, "Increment 4 actions", after the runtime privileges bullet. The action list keeps built actions only.

## 2026-12-29: round 2, marker review

- Rule: a sentence is C only if DEC-62 decides it directly. Each C (DEC-62.n) sentence was compared with the option A words of decision n.
- D-04: "Provide an archived view under current visibility." stays P, as on main. Decision 6 decides only the entry points.
- DEC-62.13: the restore lock order is New design of spec 147, section e, so it is P. "The exclusive hold grows with the project size" is in the option A words and stays C.
- Other detail moved to P:
  - the retryable `503` and "nothing commits" (DEC-62.15)
  - the restore `task.changed` frame (DEC-62.8)
  - "the project update does not change the visibility" (DEC-62.4)
  - "before Increment 4 acceptance" (DEC-62.16)
  - a managed edit that is not an access change (DEC-62.2)
  - the `risk_issue_revision` table name, the audience value name and the nonblank PUB-01 reason.
- The 50 organisation field limit cites CF-11, not DEC-62.9.
- STE: long list sentences split into shorter sentences or bullets.

## 2026-12-29: round 3, strict marker check

- Each added C segment (67) was compared with the option A words of spec 147 and the exact words of each cited requirement on main.
- 06, Increment 4 row: the packet split sentence is P. DEC-62.18 lists the packet split as P.
- 01, section 12.1: PUB-01 requires a reason for a correction or a withdrawal only. The restoration reason is spec 147 design, so it is P.
- ARCHITECTURE.md 4.5: AC-25 rule 20 makes the three PUB-01 writes bump the disclosure revision. The access-change mode is spec 147 design, so it is P. DEC-62.2 is cited only for the risk/issue text correction.
- 07, DEC-62.2: the `FOR UPDATE` hold is spec 147 cost text, not AC-25 rule 20 text, so it is P.
- Smaller fixes: AC-25 rules 3 and 5 for the viewer value rule, DEC-27(3) for the check against the current owner, the AC-10 note 3 wording for the RAG owner, and P for the I4 label bullet.
