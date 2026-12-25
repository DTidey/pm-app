# Record DEC-55, Increment 3 catalogue answers and the CF-10 wait

**Spec file:** `docs/specs/124-dec-55-i3-catalogue-answers.md`  
**Spec slug:** dec-55-i3-catalogue-answers  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- The Increment 3 acceptance record (`docs/reviews/increment-3-acceptance.md`) asks the approver seven catalogue questions, Q1 to Q7, in section 9.1.
- Item N1 of section 9.2 asks for a DEC that records the CF-10 edit wait on large fields. The write target of 04, section 5, is C.
- David Tidey answered on 2026-12-25. He chose option A for Q1 to Q7 and accepted the CF-10 wait.
- Goal: record the answers as DEC-55 in the decision register. Apply the follow-up changes that the answers need in 06, 04 and the register.
- Expected outcome: the ten 06 index entries of Q1 name their later parts. 06 has parent tests for the Increment 3 items of Q2. The AT-107 gate names the Increment 3 trigger. 04 records the CF-10 deviation.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-55 | C | 07-decision-register, section 5.34 | New. Records DEC-55.1 to DEC-55.8 |
| TEST-01 | C | 06-delivery-and-acceptance, sections 4 and 5.2 | DEC-55.1 revises ten index entries. DEC-55.2 adds parent aliases AT-140 to AT-145 |
| AT-140 to AT-145 | C | 06-delivery-and-acceptance, section 5.15 | New parent tests (DEC-55.2) |
| AT-31, AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99, AT-123 | C or C / P | 06-delivery-and-acceptance, section 5.2 | Index entries only (DEC-55.1). The test text does not change |
| DEC-45.15 (R-014 row), AT-107 | C | 07-decision-register, section 5.24 | The R-014 row names the Increment 3 trigger (DEC-55.4). AT-107 text does not change |
| Write response row | C | 04-non-functional-and-operations, section 5 | A C (DEC-55.8) note records the accepted CF-10 deviation. The row does not change |
| CF-10 | C | 01-work-management | No change. DEC-55.8 keeps one transaction |
| AT-106, AT-84, AT-130 | C | 03-access-control, 06-delivery-and-acceptance | No text change. DEC-55.3, DEC-55.7 and DEC-55.6 name the test or measurement work |
| FIX-01 | C | 06-delivery-and-acceptance, section 4 | No text change. DEC-55.5 accepts the access fixture for the Increment 3 cases |

The packet adds the requirement IDs AT-140 to AT-145 and DEC-55. It removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.34, the DEC ranges, the approval paragraphs, the DEC-45.15 R-014 row, the revision ledger and section 10.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): sections 1, 2.3 (Increment 3 row), 4 (TEST-01), 5.2, the new section 5.15 and section 6.2.
- `docs/requirements/04-non-functional-and-operations.md` (CRLF): a note in section 5 and a row in "Requirements revised or added".
- `docs/reviews/increment-3-acceptance.md`: an answer line at Q1 to Q7, at item N1 and in section 6.3.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-54 to DEC-55 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- `docs/acceptance/increment-3-catalogue.md` and its case texts.
- The case states of the acceptance record and of the catalogue run record.
- Item N4 (Increment 2 acceptance) and the "confirm" items 9, 11, 15, 21, 24, 25 and 32. David Tidey has not answered them.
- The packets that DEC-55.3, DEC-55.6 and DEC-55.7 name.
- 00-overview and its DEC range.

## Assumptions
- DEC-55 is the next free DEC number, and 5.34 is the next free register section. No "DEC-55 is reserved" line exists.
- AT-140 to AT-145 are free IDs. AT-112 to AT-119 stay unused.
- The answers and their meaning come from the job prompt of packet 124. It gives the answers in the option words of section 9.1.
- The CF-10 numbers come from test plans 112 and 114. The screen state comes from spec 117 and test plan 117.
- Packets 120 and 122 are not on main at `a0fbc40`. DEC-55.3 and DEC-55.7 name them as the job prompt does.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answers of David Tidey on 2026-12-25, the acceptance record and the catalogue. Also test plans 112, 114 and 117, and the PR draft of packet 117.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.34, records DEC-55 (Selected, C), decided and approved by David Tidey on 2026-12-25. It has eight parts, DEC-55.1 to DEC-55.8, one for each answer, in the register format of DEC-54.
- AC2: the ten 06 index entries of Q1 name the later parts of catalogue section 10. They are AT-31, AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123. An "Index revised" note keeps the old entries in a "Superseded by DEC-55.1" note.
- AC3: 06, section 5.15, holds the parent tests AT-140 to AT-145. Each bullet cites the Increment 3 row or a named DEC. The index, TEST-01 and the Increment 3 row name them. DEC-55 lists the content that the sources do not state.
- AC4: the R-014 row of DEC-45.15 names the team membership removal as the Increment 3 trigger of AT-107. It keeps the old text in a "Superseded by DEC-55.4" note.
- AC5: 04, section 5, has a C (DEC-55.8) note that records the CF-10 deviation, with the field size, the 5.7-second wait and the task page state. DEC-55.8 gives the numbers of test plans 112 and 114.
- AC6: the acceptance record has an answer line at Q1 to Q7 and at item N1. No case state changes.
- AC7: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-55 and DEC-01–DEC-55. The approval paragraphs, the section 5 introduction, the ledger and section 10 name DEC-55.
- AC8: no requirement, AT, DEC or OI ID of `origin/main` disappears. 04, 06 and 07 keep CRLF. 00-overview, 03 and the catalogue do not change.

## Security considerations
- Auth/authz impact: none. The packet changes no code. DEC-55.4 names a trigger for an existing test. It does not change an access rule.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. AT-140 keeps the current access rule for notifications.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that no new parent text widens access. Check that DEC-55.8 applies to CF-10 jobs only.

## Edge cases
- AT-31 already showed "final in 7". DEC-55.1 adds the comment journey part only.
- AT-99 already showed "flags in 5". DEC-55.1 adds the report part to the same increment.
- A parent needs a C rule that its sources do not state, for example the NT-01 omission of the actor. The parent does not restate it. DEC-55 lists it for the approver.

## Test guidance
- AC1, AC7 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.34.
- AC2 to AC6 -> manual read and the grep checks of the test plan.
- AC8 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-25: DEC-55 gets section 5.34, after section 5.33 (DEC-54).
- 2026-12-25: the index entries use the short form of the AT-54 entry, "projects, risks in 4".
- 2026-12-25: the new parents go in a new 06 section 5.15, with the IDs AT-140 to AT-145.
- 2026-12-25: 06 section 1 runs its DEC range to DEC-55, because this packet changes 06, as DEC-52 did.
