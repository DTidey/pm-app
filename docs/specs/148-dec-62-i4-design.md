# Record DEC-62, the Increment 4 design answers

**Spec file:** `docs/specs/148-dec-62-i4-design.md`  
**Spec slug:** dec-62-i4-design  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-29

## Problem statement
- Spec 147 (`docs/specs/147-increment-4-design.md`, PR #213) proposes the Increment 4 design and build plan. Its section "Decisions for David" has 17 decisions.
- On 2026-12-29 David Tidey answered every decision with the recommended option A.
- Spec 147 names this packet as build plan item I4-00. It records the answers as a DEC and applies the document changes of the "Follow-ups" section.
- Goal: record DEC-62 in the decision register. Apply the follow-ups that apply under answers A. Update every DEC range and index.
- Expected outcome: the documents describe the decided Increment 4 design. Nothing is described as built.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-62 | C | 07-decision-register, section 5.41 | New. Records DEC-62.1 to DEC-62.18 |
| PR-02, AT-93 | C / P to C | 01-work-management, 06-delivery-and-acceptance | Marker only. DEC-62.11. The text does not change |
| D-02 (owner transfer), AT-19, AT-39 (ownership transfer part) | P to C | 03-access-control, 06-delivery-and-acceptance | Marker only. DEC-62.3. The text does not change |
| D-04 ("Browse archived work") | C / P | 01-work-management | New C sentence on the entry points (DEC-62.6). The archived view sentence stays P |
| Section 12.1 limits | P to C | 01-work-management | DEC-62.11. Three new C rows |
| PR-03, PR-05, section 2.1, section 6.4, CF-05, CF-11, FND-01, MY-01, PUB-01 | C | 01-work-management | New C sentences (DEC-62.2, DEC-62.4, DEC-62.5, DEC-62.7, DEC-62.9, DEC-62.10, DEC-62.12, DEC-62.14) |
| AC-12 | C | 03-access-control | New C sentence (DEC-62.4) |
| ARCHITECTURE.md 4.5, 5.1, 5.2, 6.1, 8 | C / P | ARCHITECTURE.md | Decided design. C where DEC-62.n decides it, otherwise P (spec 147, DEC-62.18) |
| ADR-0009 | Accepted | `docs/adr/0009-live-updates.md` | New section "Increment 4 additions (DEC-62)" |

The packet adds the requirement ID DEC-62. It removes none.

## Scope
In scope:
- 07-decision-register: section 5.41, the ranges, the approval paragraph, section 2, section 5.10, the ledger and section 10.
- 00-overview: the ranges, a DEC-62 paragraph and a change row.
- 01-work-management, 03-access-control and 06-delivery-and-acceptance: the follow-ups of spec 147 under answers A, and the ranges of 03 and 06.
- ARCHITECTURE.md, sections 4.5, 5.1, 5.2, 6.1, 8 and 19. ADR-0009.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-61 to DEC-62 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, application tests, migrations and dependencies.
- Spec 147 and its open review comment on PR #213.
- The Increment 4 acceptance catalogue (I4-18).
- The "Under B only" follow-ups of spec 147.
- The header and the related-documents row of 01-work-management.

## Assumptions
- DEC-62 is the next free DEC number, and 5.41 is the next free register section.
- Spec 147 numbers its build packets I4-00 to I4-19. The records use these labels.
- A New statement of spec 147 that no decision names stays P (spec 147, "How to read the markers").

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answers of David Tidey on 2026-12-29 and spec 147.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.41, records DEC-62 (Selected, C), decided and approved by David Tidey on 2026-12-29. DEC-62.1 to DEC-62.17 give each question and the answer A in the option words of spec 147, with the spec as source. DEC-62.18 records the spec 147 design and build plan as the approved Increment 4 plan and names the parts that stay P.
- AC2: 07 has the record fields, the superseded rule text, the checked facts, the "Not changed" list and the marker changes of DEC-62. It also has a ledger row and a section 10 row.
- AC3: 01, 03 and 06 change the markers that DEC-62.3 and DEC-62.11 decide, with "Superseded by DEC-62.n" notes. The text of AT-19, AT-39 and AT-93 does not change.
- AC4: 01, 03, ARCHITECTURE.md and ADR-0009 hold each follow-up of spec 147 that applies under answers A. They describe decided design, and no part is described as built.
- AC5: every DEC range of 00, 03, 06 and 07 runs to DEC-62. The stale ranges of 00 and of the header and section 1 of 03 are fixed.
- AC6: no requirement, AT, DEC or OI ID of `origin/main` disappears. Every changed line keeps CRLF.

## Security considerations
- Auth/authz impact: none in code. DEC-62 records design for owner transfer, grants, visibility and the access-change timeouts. The build packets implement it.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- AT-39 keeps its P downgrade sentence and its historical references part. Only the ownership transfer part is C.
- The task title limit and the project and task description limits stay P. DEC-62.11 names only the risk/issue limits.
- Spec 147 names no action for the RAG, progress update, risk/issue and history routes. ARCHITECTURE.md, section 4.5, states their rules and invents no names.

## Test guidance
- AC1, AC5 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.41.
- AC2 to AC4 -> manual read and the diff checks of the test plan.
- AC6 -> the ID-loss script and the CRLF check of the test plan.

## Decision log
- 2026-12-29: DEC-62 gets section 5.41, after section 5.40 (DEC-61).
- 2026-12-29: the packet follows the form of DEC-52, the Increment 3 design answers.
