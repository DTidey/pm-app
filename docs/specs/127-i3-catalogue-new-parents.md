# Catalogue round for AT-140 to AT-145

**Spec file:** `docs/specs/127-i3-catalogue-new-parents.md`  
**Spec slug:** i3-catalogue-new-parents  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- DEC-55.2 (C) adds the parent tests AT-140 to AT-145 in 06-delivery-and-acceptance, section 5.15. Their planned increment is 3.
- DEC-55.2 says that a later catalogue round derives their child cases. Until then they have no child case, so they do not count toward Increment 3 acceptance (06, section 2.1).
- Goal: derive the atomic child cases of AT-140 to AT-145 in `docs/acceptance/increment-3-catalogue.md`, in the format of packet 115.
- Affected area: the catalogue only. No requirement, code or test changes.
- Expected outcome: each of the six parents has child cases. Each case has basis, setup, action, one expected outcome, source, planned evidence and the state Not run. The coverage tables and counts include them. Cases with no test on main are gaps.

This packet changes documents only. A spec is necessary, because `validate_pr.py` counts the packet log file as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Splits the parent aliases AT-140 to AT-145 into atomic child cases |
| AT-140 | C | 06-delivery-and-acceptance, section 5.15 | Seven child cases (NT-01, DEC-42.3, Increment 3 row) |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | Eleven child cases (BK-01, DEC-52.5, DEC-52.6, DEC-53.1) |
| AT-142 | C | 06-delivery-and-acceptance, section 5.15 | Eighteen child cases (DEC-41.1, DEC-53.1) |
| AT-143 | C / P | 06-delivery-and-acceptance, section 5.15 | Fifteen child cases (ON-02, ON-03, DEC-52.9). Six are P, because they rest on the P eligibility sentence of ON-02 |
| AT-144 | C | 06-delivery-and-acceptance, section 5.15 | Eleven child cases (KX-07, DEC-47.17, DEC-52.15) |
| AT-145 | C | 06-delivery-and-acceptance, section 5.15 | Thirteen child cases (KX-06, CF-05, DEC-52.11) |
| DEC-55.2 | C | 07-decision-register, section 5.34 | The catalogue round that DEC-55.2 asks for. No change to the register |
| DEC-55.5 | C | 07-decision-register, section 5.34 | The cases use the access fixture with the rows of each test |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: the child cases of AT-140 to AT-145. The section keeps its number, so the references to sections 9 to 14 stay valid.
  - The header, sections 2.1 and 2.4, the coverage tables of section 9 and the counts.
  - Section 10: the later parts of AT-141 and AT-143. Section 11: the new gaps.
  - Section 13: open items 3 and 14 get a note, and open items 33 to 37 are new. Section 14: an answer line at Q2.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any edit to `docs/requirements/`, ADRs, code, tests or `.github/`.
- The cases, the evidence and the open items of the other 51 parents. Their evidence keeps `db2de8c`, also where packets 120 to 123 now give a test.
- Answer lines at Q1 and Q3 to Q7. Packet 124 did not change the catalogue, and those questions belong to other parents.
- Running any test or recording a result.

## Assumptions
- Packet 127 is the number that the job brief assigns.
- Each case comes only from the parent text of 06, section 5.15, and the DEC text that the parent names (DEC-55.2). A requirement that the parent text names, for example ON-03 for the flag condition, gives the setup.
- The planned evidence cites tests on main at `9a86c0d`. The test names were read from that commit.
- A parent bullet that names a screen gives a screen case. A parent bullet with a data outcome gives an API case. A screen case is added where the parent outcome is visible only on a screen, for example the inbox row or the checklist.

## How the round derives the cases
- AT-140: one case for each assignee kind of the parent. "Current assignees" gives a case for a former assignee. "Cannot read the task" gives a project case, an operational case and a suspended case. The comment part stays in AT-64.
- AT-141: the replacement and the removal each give a case for X and a case for the other assignees. LIF-03 "for every role" gives a case for each project state (Completed, Cancelled, archived) and each role that can run the action (administrator, Contributor).
- AT-142: the four conditions of DEC-53.1 give a case for each Open project state and for each excluded task kind. Each later bullet gives one or more cases.
- AT-143: the flag gives cases from the ON-03 condition on both boards. The filter and the inactive-owner list give API and screen cases. Bullet 1 has no content of its own.
- AT-144: Back to board gives a loaded-pages case and a scroll case for each board. The store, the history state and the reload give one case each.
- AT-145: each DEC-52.11 bullet gives one or two cases.
- Owner transfer (AT-143) and bulk archive (AT-141) go to section 10 with their DEC.

## Questions for David
The parents do not hold these rules. DEC-55.2 lists D1, D2 and D5 under "Content that the sources do not state". This packet gives them no case. Section 13 of the catalogue records each one as an open item.

- D1 (open item 33). AT-140 does not state that NT-01 omits the actor. Does the next catalogue round add a case for it? Options: A. a DEC adds the NT-01 omission to AT-140, and a case follows. B. no case, the omission stays a packet test. Recommendation: A, because NT-01 is C and a test on main already checks it.
- D2 (open item 34). AT-141 does not state the BK-01 limit of 100 and the summary before confirmation. It also does not state the BK-02 atomic recheck, the non-disclosing errors, one activity event for each changed task or the roles. AT-141.6 to AT-141.11 assume the administrator and the Contributor. A DEC answer to D2 can change the set. Options: A. a DEC adds these BK-01 and BK-02 rules to AT-141, and cases follow. B. no case. Recommendation: A, because BK-01 and BK-02 are C and tests on main exist.
- D3 (open item 35). AT-143 bullet 1, "Inactive ownership/assignment cases pass", names no content beyond bullets 2 to 4. AT-143 also does not say that only an administrator can read the inactive-owner list. Options: A. a DEC states that bullets 2 to 4 are the whole of bullet 1 and adds the administrator-only read. B. a DEC lists more inactive ownership and assignment cases. Recommendation: A, because DEC-52.9 names only the flag, the filter and the list.
- D4 (open item 36). A Portfolio viewer assignee or owner is inactive only by the P eligibility sentence of ON-02. AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 also rest on that sentence, so they are P. TK-03.P (C) states the eligibility of a new assignee only. Options: A. a DEC makes the eligibility sentence C, the six cases become C, and a viewer case follows. B. the six cases stay P, and no viewer case follows. Recommendation: A, because the C condition of ON-03 uses "currently eligible" and needs a C meaning.
- D5 (open item 37). AT-144 does not state the anchor card that left the board. Options: A. a DEC adds it to AT-144, and a case follows. B. no case. Recommendation: A, because a test on main covers it.

## Acceptance criteria
- AC1: section 8 of the catalogue holds the child cases of AT-140 to AT-145. Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- AC2: each case states its basis as C, with the parent bullet source (a DEC or the Increment 3 row). A case that rests on a P sentence is P, with that source. No case states a rule that its parent and the named DECs do not state. No expected outcome names an implementation detail, for example a request parameter, a key name or a link target.
- AC3: each planned evidence cell names a test on main at `9a86c0d` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every gap of section 8.
- AC4: the coverage tables of section 9 list the six parents. The totals are 57 parents and 623 child cases: 581 C, 42 P, 510 with a test on main, 5 manual and 108 gaps.
- AC5: section 10 lists the later parts of AT-141 (bulk archive, Increment 4, DEC-52.5) and AT-143 (owner transfer, Increment 4, DEC-52.9).
- AC6: section 13 has an open item for each piece of content that the parent sources do not state. This spec asks David about each one.
- AC7: the packet changes no file under `docs/requirements/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. The case rows of the other 51 parents do not change.

## Security considerations
- Auth/authz impact: none. The packet changes no code. The cases restate access rules of the parents and of DEC-42.3, DEC-52.9 and DEC-53.1.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that AT-140.3 to AT-140.5 keep the rule that an assignee who cannot read the task gets no notification. Check that no case widens access.

## Edge cases
- A test that checks two facts gives two cases, one for each fact. Each case cites the test.
- A test proves the cases of two parents, for example the `MoreFields.test.tsx` tests for AT-56 and AT-145. Each case cites the test.
- A parametrised test proves only one parameter. The case names the parameter in brackets.
- The access fixture has Planned projects, but no test reads the outstanding tasks with a Planned project task. AT-142.4 is a gap.
- A parent bullet that refers to another parent (the AT-64 comment part, AT-106, the AT-56 named check) gives no case here.

## Test guidance
- AC1, AC3, AC4 -> the catalogue check script of test plan 127.
- AC2, AC5, AC6 -> manual read of section 8 against 06, section 5.15, and the named DECs.
- AC7 -> `git diff --stat origin/main` and a diff of the case rows outside section 8.

## Decision log
- 2026-12-26: the cases go in section 8, which held the six items without a parent test. A new section number renumbers sections 8 to 14. DEC-55 and other documents cite those numbers.
- 2026-12-26: the cases of section 8 cite main at `9a86c0d`. The other sections keep `db2de8c`.
- 2026-12-26: the six parents join table 9.1, because they are tests of 06.
- 2026-12-26 (review round 2): nine outcomes with two or more checks become one check each. The extra checks become new cases at the end of each parent. AT-141.1 and AT-141.3 become partial gaps, because their tests check the activity entry, not the stored assignees.
- 2026-12-26 (review round 3): outcomes that named an implementation detail now state the parent rule. AT-143.16 is removed, because AT-143.9 states the same parent outcome. AT-142.18 adds DEC-53.1 condition 1.
- 2026-12-26 (review round 4): six AT-143 cases rest on the P eligibility sentence of ON-02, so they are P. The AT-140 cases name AC-03, AC-17 and OPS-02 for "cannot read the task".
- 2026-12-26 (review round 5): the AT-143 parent label is C / P. AT-144.10 and AT-144.12 are removed, because the scroll offset and the loaded count in the history state are a reading through DEC-52.15. AT-144.11 becomes AT-144.10, and AT-144.13 becomes AT-144.11. AT-141.3 cites the bulk-selection Playwright test.
