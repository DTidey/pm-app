# Record DEC-52, the Increment 3 design answers

**Spec file:** `docs/specs/068-dec-52-i3-design.md`  
**Spec slug:** dec-52-i3-design  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-20

## Problem statement
- Spec 065 gives the Increment 3 design and build plan. Its section "Decisions for David" asks 15 questions. No DEC records the answers.
- David Tidey answered the 15 questions on 2026-12-20. David chose option A for decisions 1–10 and 12–15. For decision 11, David chose option B.
- Option B of decision 11 changes the confirmed KX-06 form. Spec 065 says that it needs a DEC first.
- Goal: record the answers as DEC-52, and make the document changes of the spec 065 "Follow-ups" section.
- Expected outcome: the build packets of Increment 3 can start from a recorded design. This packet is the build plan item I3-00.

This packet changes only documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file `log/068-dec-52-i3-design.md` and the two doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-52 | C | docs/requirements/07-decision-register.md, section 5.31 | New. Records the 15 answers and the approved plan in 16 parts |
| CO-01 | C / P | docs/requirements/01-work-management.md | Adds C (DEC-52.3, DEC-52.4) sentences. The other P parts stay P |
| KX-06 | C | docs/requirements/01-work-management.md | Adds the optional "More fields" section (DEC-52.11). Old text in a superseded note |
| CF-05 | C | docs/requirements/01-work-management.md | Replaces one sentence (DEC-52.11). The "required when created" rule does not change |
| BK-01 | C | docs/requirements/01-work-management.md | Adds C (DEC-52.5, DEC-52.6) sentences |
| ON-02, ON-03 | C / P | docs/requirements/01-work-management.md | Two P sentences become C (DEC-52.9). The other P parts stay P |
| Section 12.1 limits | P, partly C | docs/requirements/01-work-management.md | The comment limit and three new limits are C (DEC-52.13) |
| Increment 4 row | C | docs/requirements/06-delivery-and-acceptance.md, section 2.3 | Names bulk archive (DEC-52.5) |
| JOB-01 (durable job) | C / P | docs/ARCHITECTURE.md and ADR-0008 | ADR-0008 Accepted, Procrastinate C with its pin (DEC-52.1, DEC-52.2) |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.31, the DEC ranges, the approval paragraphs, the revision ledger and section 10.
- `docs/requirements/01-work-management.md` (CRLF): CO-01, KX-06, CF-05, BK-01, ON-02, ON-03, section 12.1 and the change table.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1, the Increment 4 row and the change table.
- `docs/adr/0008-job-queue.md` (CRLF): Status, Date, Related, the marker paragraph, "Validation result" and the change history.
- `docs/adr/0009-live-updates.md` (CRLF): the Related row, a new section "Increment 3 additions (DEC-52)" and the change history.
- `docs/ARCHITECTURE.md` (CRLF): sections 3.2, 4.5, 5.1, 5.2, 5.5, 6.1, 6.6, 7.2, 12.1 and 19.
- `docs/specs/065-increment-3-design.md`: an "Answered 2026-12-20, DEC-52.11" note in the I3-12 and I3-15 rows and the AT-56 row.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range assertions move from DEC-51 to DEC-52.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, dependencies, `pyproject.toml`, `uv.lock` and migrations.
- The Increment 3 acceptance catalogue (`docs/acceptance/`, I3-21).
- 00-overview. Its DEC ranges stop at DEC-47, and the rule of this packet updates only ranges where DEC-51 appears.
- The P marker of the queue library in the 06 Increment 3 row, JOB-01 and ARCHITECTURE.md section 7. A later docs packet aligns them.
- Any other change to spec 065.

## Assumptions
- The answers are the answers that the job prompt of packet 068 records.
- DEC-52 is the next free DEC number, and 5.31 is the next free register section.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: spec 065 and the answers of David Tidey.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.31, records DEC-52 (C) with 16 parts. DEC-52.1–DEC-52.15 give the question, the answer in the option words of spec 065 and the source. DEC-52.16 records the approved plan and the parts that stay P.
- AC2: KX-06 and the CF-05 sentence change for DEC-52.11, with the old text in "Superseded by DEC-52.11" notes. CF-05 keeps "All custom fields are optional on tasks" and the "required when created" rule.
- AC3: 01-work-management records CO-01 (DEC-52.3, DEC-52.4), BK-01 (DEC-52.5, DEC-52.6), ON-02 and ON-03 (DEC-52.9) and the section 12.1 limits (DEC-52.13). 06 names bulk archive in the Increment 4 row.
- AC4: ADR-0008 is Accepted (DEC-52.1) with the decision date, and "Validation result" names CF-10 as the first job. The old status text stays in a superseded note.
- AC5: ADR-0009 and ARCHITECTURE.md sections 3.2, 4.5, 5.1, 5.2, 5.5, 6.1, 6.6, 7.2 and 12.1 record the decided design. A sentence is C only where DEC-52 decides it. The other design text is P (spec 065, DEC-52.16). No text describes Increment 3 as built.
- AC6: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-52 and DEC-01–DEC-52. The approval paragraphs, the ledger and section 10 name DEC-52. Section 1 of 06 gives DEC-01–DEC-52.
- AC7: no requirement, AT, DEC or OI ID of `origin/main` disappears. The changed lines of the CRLF files use CRLF. No added line holds a `PM-nnn` reference.

## Security considerations
- Auth/authz impact: none. The packet changes no code. The recorded design keeps the access rules of spec 065 (AC-09, AC-18, AC-23–AC-29).
- Input handling or injection risk: none in this packet. DEC-52.13 records the comment and field label limits for the build packets.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. DEC-52.10 keeps the values of a retired field out of the activity.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: DEC-52.2 approves `procrastinate==3.12.0` as a runtime dependency. This packet does not add it. The build packet I3-18 adds it, with Dependabot and `pip-audit` coverage.
- Security notes for reviewers/testers: check that DEC-52.16 marks the design detail P, and that no document describes Increment 3 as built.

## Edge cases
- Decision 11 is option B, not the recommended option. KX-06 is C, so its old text stays in a superseded note.
- KX-06 requires a Project or Operational choice on a team board. DEC-52.11 says "No custom field is a required input" and does not remove that choice.
- 00-overview and 06 had no DEC-48–DEC-51. 06 gets the range DEC-01–DEC-52, because this packet changes 06. 00-overview keeps its range.

## Test guidance
- AC1, AC6 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.31.
- AC2, AC3, AC4, AC5 -> manual read, and the grep checks of the test plan.
- AC7 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-20: DEC-52 gets section 5.31, after section 5.30 (DEC-50).
- 2026-12-20: the two doc tests that pin the DEC-51 range change to DEC-52, as packet 061 did for DEC-51.
- 2026-12-20: the 4.5 lock step for field definitions is a P note after the C (DEC-29.4) list. The approver can make it C in a later DEC.
