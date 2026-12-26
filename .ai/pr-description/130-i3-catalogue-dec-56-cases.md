## Summary

Spec: `docs/specs/130-i3-catalogue-dec-56-cases.md`

This packet is the catalogue round that DEC-56 asks for. It adds the DEC-56 child cases of AT-140, AT-141, AT-143 and AT-144 to `docs/acceptance/increment-3-catalogue.md`, section 8. It changes six AT-143 cases from P to C (DEC-56.4). This packet changes no code, test or requirement.

| DEC-56 part | Parent | New cases | Test on main | Gap |
|---|---|---|---|---|
| DEC-56.1 | AT-140 | AT-140.8 | 1 | 0 |
| DEC-56.2 | AT-141 | AT-141.12 to AT-141.46 (35) | 27 | 8 |
| DEC-56.3 | AT-143 | AT-143.16 | 1 | 0 |
| DEC-56.4 | AT-143 | AT-143.17 to AT-143.19 (3). AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 change from P to C | 3 | 0 |
| DEC-56.5 | AT-144 | AT-144.12 | 1 | 0 |
| **Total** | | **41, all C** | **33** | **8** |

The catalogue now has 57 parents and 664 child cases: 628 C, 36 P, 543 with a test on main, 5 manual and 116 gaps.

- [x] AC1: section 8 of the catalogue holds the DEC-56 cases: AT-140.8 (DEC-56.1), AT-141.12 to AT-141.46 (DEC-56.2), AT-143.16 (DEC-56.3), AT-143.17 to AT-143.19 (DEC-56.4) and AT-144.12 (DEC-56.5). Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- [x] AC2: each new case comes only from the DEC-56 text and the requirements that it names. No case states content that DEC-56 does not state. This spec asks David about each such point.
- [x] AC3: AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 have the basis C (DEC-56.4). Their other cells do not change. The AT-143 parent line and its row in table 9.1 say C.
- [x] AC4: each planned evidence cell of a new case names a test on main at `572d242` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every new gap.
- [x] AC5: the totals of section 9 are 57 parents and 664 child cases: 628 C, 36 P, 543 with a test on main, 5 manual and 116 gaps.
- [x] AC6: section 13 marks open items 33 to 37 as closed by DEC-56 and this packet, with their cases. Open items 38 to 40 record the questions E1 to E3.
- [x] AC7: the packet changes no file under `docs/requirements/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. No case row of another parent changes. No existing case changes, except the basis of the six AT-143 cases.

Security review disposition: no meaningful security impact. The packet changes no code. The new cases restate C access rules. AT-141.24, AT-141.35 and AT-141.36 keep the hidden task hidden. AT-141.46 and AT-143.16 refuse the roles that DEC-56 names. No case widens access.

## Changes

- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: 41 new cases. The basis of six AT-143 cases is C (DEC-56.4). The AT-143 parent line is C and names DEC-56.3 for bullet 1.
  - Header: the revision row names packet 130. Section 2.4 and the section 8 introduction: the new cases cite main at `572d242`.
  - Section 9: the rows of AT-140, AT-141, AT-143 and AT-144, and the new totals.
  - Section 11: eight new gap rows.
  - Section 13: a closing note at open items 33 to 37. New open items 38 to 40.
- New: `docs/specs/130-i3-catalogue-dec-56-cases.md`, `docs/test-plans/130-i3-catalogue-dec-56-cases.md`, this PR draft, `docs/changelog/unreleased/130-i3-catalogue-dec-56-cases.md` and `log/130-i3-catalogue-dec-56-cases.md`.

## Tests

No test changes. The test plan holds the catalogue check script, adapted from test plans 115 and 127, and a row comparison. The script checks the fields, the IDs, the gap and manual tables and every cited test at its commit.

## Items for the approver

Questions for David (spec, "Questions for David"). The catalogue records each one as an open item. No case comes from them.

- E1 (open item 38): DEC-56.2 does not state what a non-disclosing error is. The new cases check only that the answer does not name the hidden task. The "same answer as a missing task ID" rule is a P sentence of 01, section 6.3. Recommendation: A, a DEC states the C meaning, and a case follows.
- E2 (open item 39): DEC-56.5 names no board. The test on main uses the project board, so AT-144.12 is a project board case. Recommendation: A, a team board case follows. It is a gap.
- E3 (open item 40): BK-02 does not state that a selected task that does not change gets no activity event. Recommendation: A, a DEC states it, and a case follows.

Other points for review:

- DEC-56.4 says "a Portfolio viewer case". AT-143 has two Portfolio viewer bullets, so the round adds AT-143.17 (assignee) and AT-143.18 (owner). It also adds AT-143.19, the read part of the now C eligibility sentence.
- The six AT-143 cases keep their source cell "ON-02, ON-03, DEC-52.9". Only the basis cell names DEC-56.4.
- AT-141.6 to AT-141.11 keep their set. DEC-56.2 names the Contributor and the administrator who can view the task. A Portfolio viewer gets the AC-02 refusal (AT-141.46).
- AC-15 gives no AT-141 case. BK-01 has no bulk project-link change.
- `admin` is not a member of Platform in the access fixture. So `test_retirement_checklist` proves the AC-17 administrator authority of AT-141.42.
- AT-141.40 is a partial gap. Its test commits the change before a concurrent grant removal.
- AT-141.12, AT-141.41 and AT-141.42 state "The service accepts the batch", because their tests assert the answer, not the stored team.

## Not in this PR (Follow-ups)

- A test-only packet for the eight new gaps: AT-141.23, AT-141.32, AT-141.38, AT-141.39, AT-141.40, AT-141.43, AT-141.44 and AT-141.45.
- A DEC packet for the answers to E1 to E3, and a later catalogue round for any cases that they add.
- The Increment 3 acceptance run of the 41 new cases.

## Checks

- Catalogue check (test plan 130): 57 parents, 664 cases, basis C 628 and P 36, evidence 543, gaps 116, manual 5, 0 problems. The same check with every case at `572d242`: 0 problems.
- Row comparison (test plan 130): no old case row changed, except the basis cell.
- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make changelog-check`: pass, 66 fragments.
- `make test`: pass. pytest 5454 passed. Vitest 80 files, 1571 tests passed. The web build and the no-eval check pass.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- Style: no semicolon outside code, no contraction, no forbidden word and no sentence over 25 words in the added lines.
- `make security`: not run. The packet changes no code and no dependency.
- No `make e2e-dev`. This is a docs packet.
