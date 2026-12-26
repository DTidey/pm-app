## Summary

Spec: `docs/specs/133-i3-catalogue-dec-58-cases.md`

This packet is the catalogue round that DEC-58 asks for. It adds the DEC-58 child cases of AT-141 and AT-144 to `docs/acceptance/increment-3-catalogue.md`, section 8. It closes open items 38 to 40. This packet changes no code, test or requirement.

| DEC-58 part | Parent | New cases | Test on main | Gap |
|---|---|---|---|---|
| DEC-58.1 | AT-141 | AT-141.47 (team change), AT-141.48 (replacement) | 1 (AT-141.48) | 1 (AT-141.47, partial) |
| DEC-58.2 | AT-144 | AT-144.13 (team board) | 0 | 1 |
| DEC-58.3 | AT-141 | AT-141.49 (team change), AT-141.50 (replacement) | 0 | 2 (both partial) |
| **Total** | | **5, all C** | **1** | **4** |

The catalogue now has 57 parents and 669 child cases: 633 C, 36 P, 544 with a test on main, 5 manual and 120 gaps.

- [x] AC1: section 8 of the catalogue holds the DEC-58 cases: AT-141.47 and AT-141.48 (DEC-58.1), AT-144.13 (DEC-58.2), and AT-141.49 and AT-141.50 (DEC-58.3). Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- [x] AC2: each new case comes only from the DEC-58 text and the requirements that it names. No case states content that DEC-58 does not state. This spec asks David about each such point.
- [x] AC3: each planned evidence cell of a new case names a test on main at `a999ba5` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every new gap.
- [x] AC4: section 9 gives 57 parents and 669 child cases: 633 C, 36 P, 544 with a test on main, 5 manual and 120 gaps.
- [x] AC5: section 13 marks open items 38 to 40 as closed by DEC-58 and this packet, with their cases.
- [x] AC6: the packet changes no file under `docs/requirements/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. No existing case row changes.

Security review disposition: no meaningful security impact. The packet changes no code. AT-141.47 and AT-141.48 restate the C non-disclosure rule of DEC-58.1 and keep the hidden task hidden. No case widens access.

## Changes

- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: five new cases. The introduction names DEC-58 and packet 133.
  - Header: the revision row names packet 133. Section 2.4 and the section 8 introduction: the new cases cite main at `a999ba5`.
  - Section 9: the rows of AT-141 and AT-144, and the new totals.
  - Section 11: four new gap rows.
  - Section 13: a closing note at open items 38 to 40.
- New: `docs/specs/133-i3-catalogue-dec-58-cases.md`, `docs/test-plans/133-i3-catalogue-dec-58-cases.md`, this PR draft, `docs/changelog/unreleased/133-i3-catalogue-dec-58-cases.md` and `log/133-i3-catalogue-dec-58-cases.md`.

## Tests

No test changes. The test plan holds the catalogue check script, adapted from test plans 115, 127 and 130, and a row comparison. The script checks the fields, the IDs, the gap and manual tables and every cited test at its commit.

## Items for the approver

Questions for David (spec, "Questions for David"). No case comes from them.

- F1. Preview cases of DEC-58.1: the new cases cover the bulk change only. Item 1 of the approver items of packet 132 (is the preview in the scope of DEC-58.1?) is open. Recommendation: A, after a "yes", a later catalogue round adds a preview case for each action.
- F2. Evidence of AT-141.48: DEC-58 names only `test_bk02_last_of_hundred_hidden`. This round also cites `test_bk02_replacement_hidden`. It sends the preview and the write with a hidden task and with a missing task ID, and asserts the same full answer for each. Recommendation: A, accept the citation.

Other points for review:

- DEC-58.1 and DEC-58.3 say "a bulk change". AT-141 has two actions, so each part gives a team change case and a replacement case, as packet 130 did for AT-141.33 and AT-141.34.
- AT-141.47 is a partial gap. `test_bk02_last_of_hundred_hidden` sends no write with a missing task ID. It compares the write with the hidden task against the preview with a missing task ID.
- AT-141.49 and AT-141.50 are partial gaps. The code on main writes activity entries only for the changed tasks, but no test reads them for the unchanged task.
- AT-144.13 is a plain gap. The anchor test on main uses the project board only.
- The approver items 1 and 2 of packet 132 stay open. This packet does not answer them.

## Not in this PR (Follow-ups)

- A test-only packet for the four new gaps: AT-141.47, AT-141.49, AT-141.50 and AT-144.13.
- The answers to the approver items 1 and 2 of packet 132, and a later catalogue round for any preview case (F1).
- The Increment 3 acceptance run of the five new cases.

## Checks

- Catalogue check (test plan 133): 57 parents, 669 cases, basis C 633 and P 36, evidence 544, gaps 120, manual 5, 0 problems. The same check with every case at `a999ba5`: 0 problems.
- Row comparison (test plan 133): no old case row changed. The diff only adds rows.
- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make changelog-check`: pass, 69 fragments.
- `make test` (full run): pytest 5454 passed in 25.8 minutes. Vitest 80 files, 1571 tests passed. The web build passes. "No eval or Function constructor in dist."
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- Style: no semicolon outside code, no contraction, no forbidden word and no new sentence over 25 words in the added lines.
- `make security`: not run. The packet changes no code and no dependency.
- No `make e2e-dev`. This is a docs packet.
