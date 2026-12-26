# Record DEC-56, rules for AT-140 to AT-145

**Spec file:** `docs/specs/129-dec-56-i3-new-parent-rules.md`  
**Spec slug:** dec-56-i3-new-parent-rules  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- Spec 127 derives the catalogue cases of the parents AT-140 to AT-145. It asks the approver five questions, D1 to D5, in "Questions for David".
- `docs/acceptance/increment-3-catalogue.md`, section 13, records them as open items 33 to 37.
- David Tidey answered on 2026-12-26. He chose option A for each question:
  - D1 (item 33): AT-140 states that the NT-01 notification omits the actor. A catalogue case follows.
  - D2 (item 34): AT-141 states the BK-01 limit and summary, the BK-02 rules and the roles. Cases follow.
  - D3 (item 35): AT-143 bullet 1 is the whole of bullets 2 to 4. Only an administrator can read the inactive-owner list.
  - D4 (item 36): the ON-02 eligibility sentence becomes C. Six AT-143 cases become C later, and a viewer case follows.
  - D5 (item 37): AT-144 states the outcome for an anchor card that left the board. A case follows.
- Goal: record the answers as DEC-56 in the decision register. Apply the follow-up changes in 06, 01, the catalogue and the register.
- Expected outcome: AT-140, AT-141, AT-143 and AT-144 state the rules. The ON-02 eligibility sentence is C. Section 13 of the catalogue notes the answers.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-56 | C | 07-decision-register, section 5.35 | New. Records DEC-56.1 to DEC-56.5 |
| AT-140 | C | 06-delivery-and-acceptance, section 5.15 | New bullet: the notification omits the actor (DEC-56.1) |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | New bullets: the BK-01 and BK-02 rules and the roles (DEC-56.2) |
| AT-143 | C | 06-delivery-and-acceptance, section 5.15 | New bullets: the content of bullet 1, the administrator-only read, the eligibility meaning and the Portfolio viewer outcome (DEC-56.3, DEC-56.4) |
| AT-144 | C | 06-delivery-and-acceptance, section 5.15 | New bullet: the anchor card that left the board (DEC-56.5) |
| ON-02 | C / P | 01-work-management | The eligibility sentence changes from P to C (DEC-56.4). The other P sentence stays P |
| NT-01, BK-01, BK-02, ON-03, TK-03.P, KX-07 | C or C / P | 01-work-management | No change. They are the sources of the new bullets |
| AC-02, AC-08, AC-15, AC-17, AC-19 | C | 03-access-control | No change. AT-141 quotes AC-02, AC-08 and AC-17 for the roles of DEC-56.2 |
| DEC-55.2 | C | 07-decision-register, section 5.34 | One added note: DEC-56 adds three of its listed items to their parents |

The packet adds the requirement ID DEC-56. It removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.35, the DEC ranges, the approval paragraph and the section 5 introduction. Also a note in section 5.34, the revision ledger and section 10.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): sections 1, 5.15 and 6.2.
- `docs/requirements/01-work-management.md` (CRLF): the ON-02 marker and a row in section 14.8.
- `docs/acceptance/increment-3-catalogue.md`: an answer note at items 33 to 37 of section 13.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-55 to DEC-56 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- The case rows of the catalogue. A later catalogue packet adds the cases and the marker changes of DEC-56.4.
- Increment 2 acceptance and the AT-136.11 deferral. A later DEC answers them.
- 00-overview and its DEC range.

## Assumptions
- DEC-56 is the next free DEC number, and 5.35 is the next free register section. No "DEC-56 is reserved" line exists.
- The answers are those of David Tidey on 2026-12-26, listed in the problem statement. The register records them in the option words of spec 127.
- DEC-56.2 reads the per-action permission of BK-02 as the permission of the single change. AT-141 quotes AC-08 and AC-17 in their own words, with the AC-15 and AC-19 exceptions that AC-08 names.
- For a project owner, the eligibility sentence applies through its role part. The C queue sentence of ON-02 says "role-ineligible".

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answers of David Tidey on 2026-12-26, spec 127, the catalogue and the source requirements.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.35, records DEC-56 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has five parts, DEC-56.1 to DEC-56.5, one for each answer, in the register format of DEC-55.
- AC2: AT-140 states that the notification omits the actor, with NT-01 as its source.
- AC3: AT-141 states the BK-01 limit of 100 and the summary before confirmation. It also states the BK-02 atomic recheck, the whole-batch refusal, the non-disclosing errors, one activity event for each changed task and the roles.
- AC4: AT-143 states that its first bullet has no content beyond the flag, the filter and the list. It states that only an administrator can read the list. It states the C eligibility meaning and the Portfolio viewer outcome.
- AC5: ON-02 marks its eligibility sentence C (DEC-56.4). A "Superseded by DEC-56.4" note keeps the old marker. The other P sentence stays P.
- AC6: AT-144 states that Back to board scrolls to the stored offset when the anchor card has left the board.
- AC7: the catalogue, section 13, has an answer note at items 33 to 37. No case row changes.
- AC8: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-56 and DEC-01–DEC-56. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-56.
- AC9: no requirement, AT, DEC or OI ID of `origin/main` disappears. 01, 06 and 07 keep CRLF. No existing bullet of AT-140 to AT-145 changes.

## Security considerations
- Auth/authz impact: none on code. The packet changes no code. DEC-56.2 and DEC-56.3 restate existing C access rules in acceptance tests. They do not widen access.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. DEC-56.2 keeps the non-disclosing errors. DEC-56.3 keeps the inactive-owner list for administrators only.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that no new bullet gives a role more than AC-02, AC-08, AC-15, AC-17, AC-19 or DEC-52.9 give.

## Edge cases
- No requirement lists the roles of a bulk action. DEC-56.2 reads them from the per-action permission of BK-02. AT-141 quotes the source words of AC-08 and AC-17. DEC-56 records this under "Derived content".
- The eligibility sentence speaks of a person who can read the task. A project owner has no task. DEC-56.4 applies the role part to the owner.
- The anchor test on main uses a stored count of one page. AT-144 states only the scroll outcome. It does not state the loaded counts for this case.

## Test guidance
- AC1, AC8 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.35.
- AC2 to AC7 -> manual read and the grep checks of the test plan.
- AC9 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-26: DEC-56 gets section 5.35, after section 5.34 (DEC-55).
- 2026-12-26: the new rules are added bullets. No existing bullet of AT-140 to AT-145 changes, so no "Superseded" note is needed in section 5.15.
- 2026-12-26: 06 section 1 runs its DEC range to DEC-56, because this packet changes 06, as DEC-55 did.
- 2026-12-26: 01 keeps its header range, as DEC-52 and DEC-53 did.
- 2026-12-26 (review round 2): the AT-141 role bullets quote AC-08 and AC-17. The viewer bullet states the outcome only. The round removes the sentences that went beyond their source.
