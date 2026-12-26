# Catalogue cases for DEC-56

**Spec file:** `docs/specs/130-i3-catalogue-dec-56-cases.md`  
**Spec slug:** i3-catalogue-dec-56-cases  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- DEC-56 (C) answers the questions D1 to D5 of spec 127. It adds rules to the parent tests AT-140, AT-141, AT-143 and AT-144 in 06-delivery-and-acceptance, section 5.15.
- DEC-56 says that a later catalogue round adds the cases. It also says that the six AT-143 cases that rest on the eligibility sentence of ON-02 become C.
- Goal: add the child cases that DEC-56 needs to `docs/acceptance/increment-3-catalogue.md`, section 8, in the format of packet 127. Change the basis of the six AT-143 cases from P to C.
- Affected area: the catalogue only. No requirement, code or test changes.
- Expected outcome: each DEC-56 part has its cases. Section 9 gives the new counts. Section 11 lists the new gaps. Section 13 marks open items 33 to 37 as closed.

This packet changes documents only. A spec is necessary, because `validate_pr.py` counts the packet log file as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Splits the DEC-56 bullets of AT-140, AT-141, AT-143 and AT-144 into atomic child cases |
| AT-140 | C | 06-delivery-and-acceptance, section 5.15 | One case: the notification omits the actor (NT-01, DEC-56.1) |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | 35 cases: the BK-01 limit and summary, the BK-02 rules and the roles (BK-01, BK-02, AC-02, AC-08, AC-17, DEC-56.2) |
| AT-143 | C | 06-delivery-and-acceptance, section 5.15 | Four cases: the administrator-only read (DEC-56.3) and the C eligibility meaning (ON-02, DEC-56.4). Six cases change from P to C |
| AT-144 | C | 06-delivery-and-acceptance, section 5.15 | One case: the anchor card that left the board (KX-07, DEC-56.5) |
| DEC-56 | C | 07-decision-register, section 5.35 | The catalogue round that DEC-56 asks for. No change to the register |
| ON-02 | C (eligibility sentence, DEC-56.4) | 01-work-management | The basis of six AT-143 cases and of the new Portfolio viewer cases |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: the cases AT-140.8, AT-141.12 to AT-141.46, AT-143.16 to AT-143.19 and AT-144.12. The basis of AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 changes from P to C. The AT-143 parent line is C.
  - The header revision row, section 2.4 and the introduction of section 8.
  - Section 9: the coverage tables and the totals. Section 11: the new gaps.
  - Section 13: a closing note at open items 33 to 37. New open items 38 to 40.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any edit to `docs/requirements/`, ADRs, code, tests or `.github/`.
- The case rows of the other parents. The setup, action, outcome, source and evidence of the existing cases. Only the basis of the six AT-143 cases changes.
- Running any test or recording a result.

## Assumptions
- Packet 130 is the number that the job brief assigns.
- Each new case comes only from the DEC-56 text, the AT-140 to AT-144 bullets that DEC-56 adds, and the requirements that they name.
- The new cases cite tests on main at `572d242`. The test names were read from that commit. The other cases of section 8 keep `9a86c0d`.
- A new case takes the next free ID of its parent (section 2.5).

## How the round derives the cases
- DEC-56.1: one case. The assignee who moves the task gets no status notification (AT-140.8).
- DEC-56.2, BK-01: the limit gives four cases: 100 IDs, 101 IDs, a filter in place of IDs and the screen cap (AT-141.12 to AT-141.15). The summary gives an API case and a screen case for the action, the count, the resulting team and the resulting assignees (AT-141.16 to AT-141.23).
- DEC-56.2, BK-02: the recheck gives one case for each named check: visibility, per-action permission, destination team, destination person, lifecycle and revision (AT-141.24 to AT-141.29). "One stale, denied or invalid item" gives one case for each kind (AT-141.30 to AT-141.32). The atomic transaction gives one case for each action (AT-141.33, AT-141.34). The non-disclosing errors give an API case and a screen case (AT-141.35, AT-141.36). The activity rule gives one case for each action (AT-141.37, AT-141.38).
- DEC-56.2, roles: AC-08 gives three cases (AT-141.39 to AT-141.41). They are a Contributor with no team and no assignment, a Contributor who is not an assignee, and an administrator. AC-17 gives four cases (AT-141.42 to AT-141.45). They are the administrator and the member of the new team for a re-teaming, and the two conditions on a new operational assignee. AC-02 gives the Portfolio viewer refusal (AT-141.46). The AC-17 non-member refusal is AT-141.25.
- DEC-56.3: one case for the read by the other roles (AT-143.16). Bullet 1 gives no case.
- DEC-56.4: the six cases become C. A Portfolio viewer assignee and a Portfolio viewer owner give one case each (AT-143.17, AT-143.18). The read part of the eligibility sentence gives AT-143.19.
- DEC-56.5: one case on the project board (AT-144.12).

## Questions for David
DEC-56 does not state these points. This packet gives them no case. Section 13 of the catalogue records each one as an open item.

- E1 (open item 38). DEC-56.2 states that the errors are non-disclosing. It does not state what a non-disclosing answer is. AT-141.35 and AT-141.36 check only that the answer does not name the hidden task. The rule that a hidden task gets the same answer as a missing task ID is a P sentence of 01, section 6.3. Options: A. a DEC states the C meaning: the same answer as for a missing task ID, and a case follows. B. no case. Recommendation: A, because `test_bk02_last_of_hundred_hidden` already checks it, and DEC-37.8 states the same rule for a project-link change.
- E2 (open item 39). DEC-56.5 does not name a board. The test on main uses the project board, so AT-144.12 is a project board case. Options: A. a team board case follows, as for AT-144.3 and AT-144.4. It is a gap. B. one case is enough. Recommendation: A, because AT-144 splits the scroll cases by board.
- E3 (open item 40). BK-02 commits "one activity event per changed task". It does not state that a selected task that does not change gets no activity event. Options: A. a DEC states it, and a case follows. B. no case. Recommendation: A, because the rule names only the changed tasks, and a C sentence removes the doubt for the acceptance run.

## Acceptance criteria
- AC1: section 8 of the catalogue holds the DEC-56 cases: AT-140.8 (DEC-56.1), AT-141.12 to AT-141.46 (DEC-56.2), AT-143.16 (DEC-56.3), AT-143.17 to AT-143.19 (DEC-56.4) and AT-144.12 (DEC-56.5). Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- AC2: each new case comes only from the DEC-56 text and the requirements that it names. No case states content that DEC-56 does not state. This spec asks David about each such point.
- AC3: AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 have the basis C (DEC-56.4). Their other cells do not change. The AT-143 parent line and its row in table 9.1 say C.
- AC4: each planned evidence cell of a new case names a test on main at `572d242` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every new gap.
- AC5: the totals of section 9 are 57 parents and 664 child cases: 628 C, 36 P, 543 with a test on main, 5 manual and 116 gaps.
- AC6: section 13 marks open items 33 to 37 as closed by DEC-56 and this packet, with their cases. Open items 38 to 40 record the questions E1 to E3.
- AC7: the packet changes no file under `docs/requirements/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. No case row of another parent changes. No existing case changes, except the basis of the six AT-143 cases.

## Security considerations
- Auth/authz impact: none. The packet changes no code. The new cases restate C access rules: the Portfolio viewer refusal, the AC-17 team rules, the administrator-only list and the non-disclosing errors.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that AT-141.24, AT-141.35 and AT-141.36 keep the hidden task hidden. Check that AT-143.16 and AT-141.46 refuse the roles that DEC-56 names. Check that no case widens access.

## Edge cases
- A test with several items proves the case of one item, for example `test_bk02_denied_items`. The case names only that item.
- A parametrised test proves only some parameters. The case names them in brackets.
- A test that proves the outcome only together with another action, for example a concurrent grant removal, gives "Gap. Partial:".
- AC-15 gives no AT-141 case. BK-01 has no bulk project-link change, so no bulk action of Increment 3 changes the project link.
- AT-143.5 and AT-143.19 cover the operational and the read parts of the eligibility sentence. AT-143.1 covers the suspended part. AT-143.17 covers the role part.

## Test guidance
- AC1, AC3, AC4, AC5 -> the catalogue check script of test plan 130.
- AC2, AC6 -> manual read of the new cases against 06, section 5.15, and DEC-56 in 07, section 5.35.
- AC7 -> `git diff --stat origin/main` and the row comparison of test plan 130.

## Decision log
- 2026-12-26: the new cases cite main at `572d242`. The other cases of section 8 keep `9a86c0d`.
- 2026-12-26: DEC-56.4 says "a Portfolio viewer case". AT-143 has two Portfolio viewer bullets, so each gives a case (AT-143.17, AT-143.18). The read part of the eligibility sentence gives AT-143.19.
- 2026-12-26: the role cases of AT-141 do not change AT-141.6 to AT-141.11. The roles of DEC-56.2 are the Contributor and the administrator who can view the task.
