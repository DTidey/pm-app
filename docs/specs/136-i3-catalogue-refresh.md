# Increment 3 catalogue refresh

**Spec file:** `docs/specs/136-i3-catalogue-refresh.md`  
**Spec slug:** i3-catalogue-refresh  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-27

## Problem statement
- The Increment 3 gap test packets 120, 121, 122, 123, 126 and 135 are on main. Their tests prove most of the Gap cases of `docs/acceptance/increment-3-catalogue.md`.
- The catalogue still cites "Gap" or "Gap. Partial:" for these cases, and section 9 still counts 120 gaps.
- DEC-59.3 (C) puts the preview of a bulk change in the scope of DEC-58.1. It answers question F1 of spec 133. The catalogue has no preview case for it yet.
- David Tidey answered question F2 of spec 133 with option A on 2026-12-26. The catalogue does not record the answer.
- Goal: refresh the evidence of the proved cases, add the DEC-59.3 preview cases, record the F2 answer and recount the totals.
- Affected area: the catalogue only. No requirement, code or test changes.
- Expected outcome: each proved case cites its test on main at `7fcc30c`. Sections 9, 11 and 13 match the case rows.

This packet changes documents only. A spec is necessary, because `validate_pr.py` counts the packet log file as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Refreshes the planned evidence of the atomic child cases. Adds two child cases of AT-141 |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | Two preview cases: a hidden task gets the same preview answer as a missing task ID (BK-01, BK-02, DEC-58.1, DEC-59.3) |
| AT-145 | C | 06-delivery-and-acceptance, section 5.15 | AT-145.8 cites the packet 135 test. The meaning of "can write" in DEC-52.11 goes to the approver |
| BK-01, BK-02 | C | 01-work-management | The source of the preview cases. Their rule text does not change |
| DEC-59.3 | C | 07-decision-register, section 5.38 | The catalogue round for the preview of a bulk change. No change to the register |

The packet adds no requirement ID and removes none. The other parents of the refreshed cases keep their requirement IDs. Only their evidence cells change.

## Scope
In scope:
- `docs/acceptance/increment-3-catalogue.md`:
  - The planned evidence cell of each case that a gap test packet proves.
  - Section 8: the cases AT-141.51 and AT-141.52. The F2 answer at AT-141.48.
  - The header revision row, section 2.4 and the introduction of section 8.
  - Section 9: the coverage tables and the totals. Section 11: the gap list.
  - Section 13: notes at the open items that the new evidence answers.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any edit to `docs/requirements/`, `docs/reviews/`, ADRs, code, tests or `.github/`.
- The setup, action, expected outcome, basis and source of every existing case.
- Running any test or recording a result. Every state stays Not run.
- New cases other than the DEC-59.3 preview cases.
- AT-60.8. Packet 114 proves it, and packet 114 is not one of the gap test packets of this round.

## Assumptions
- Packet 136 is the number that the job brief assigns.
- Each refreshed cell cites a test on main at `7fcc30c`. The test names and titles were read from that commit.
- A case changes from a gap to a test only when its test exists on main and asserts the full expected outcome.
- A new case takes the next free ID of its parent (section 2.5).

## How the round reads the evidence
- The "Tests" table of each gap test packet names the test of each case. Each test was read at `7fcc30c` against the setup, action and expected outcome of its case.
- Parametrised pytest tests cite the parameter ID in brackets after the test, as the catalogue does for `test_validation` (`blank`).
- AT-84.9 to AT-84.11 use the 2-second bound of `RT01_SECONDS`. AT-84.12 already cites a test with this bound. Open item 10 states that AT-130 is the time measure.
- AT-84.8 and AT-84.13 name LIVE and WEB. Their outcomes are the counts and the refetch of the user. The new tests read them through the API. The gap notes of both cases asked for these reads.
- AT-107.17 asks that no R value stays in the stored query data. The new test checks the rendered views and the storage writes, not the stored query data. It stays "Gap. Partial:".
- AT-130.11 and AT-130.13: DEC-55.6 makes the AT-130 tool of packet 126 their evidence. The tool plans the team board and two-board changes. Its runner fails a run when a planned change is missing.
- DEC-59.3: one preview case for each bulk action whose write case DEC-58.1 added (AT-141.47, AT-141.48).

## Questions for David
- G1. AT-145.8, the meaning of "can write" in DEC-52.11. The field list carries no write flag. The packet 135 test reads a writable field as an active task field of the organisation or of the chosen project (`_available` in `api/src/pm/modules/fields/task_values.py`). Options: A. confirm this reading. B. another reading, and a later test packet follows. Recommendation: A, because it is the rule of the server for a create value.
- G2. AT-107.17, the stored query data. Options: A. a later test packet reads the stored query data of both tabs. B. accept the rendered views and the storage writes as the evidence. Recommendation: A, because the case names the stored query data.
- G3. AT-84.8 and AT-84.13 cite API reads for a LIVE and WEB setup. Options: A. accept the API read as the outcome. B. a later test packet adds a screen check. Recommendation: A, because the screen shows the values of that read.

## Acceptance criteria
- AC1: each case of the gap test packets 120, 121, 122, 123, 126 and 135 cites its test on main at `7fcc30c` when the test exists and asserts the full expected outcome. Otherwise it keeps "Gap. Partial:" with the new test. No setup, action, expected outcome, basis, source or state of an existing case changes.
- AC2: section 8 holds AT-141.51 and AT-141.52, one DEC-59.3 preview case for each bulk action. Each case has the eight fields of section 2.3 and the state Not run. Each evidence cell names a test on main that asserts the outcome, or says "Gap" or "Gap. Partial:".
- AC3: AT-141.48 records that David Tidey accepted `test_bk02_replacement_hidden` as its evidence on 2026-12-26 (spec 133, F2, answer A). Open item 38 closes F1 and F2.
- AC4: AT-145.8 cites the packet 135 test. The PR draft asks the approver about the meaning of "can write" in DEC-52.11. Open item 14 stays open for the reading.
- AC5: section 9 gives 57 parents and 671 child cases: 635 C, 36 P, 664 with a test on main, 5 manual and 2 gaps. Section 11 lists exactly the 2 gaps. Section 13 notes the answered open items.
- AC6: the packet changes no file under `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`.

## Security considerations
- Auth/authz impact: none. The packet changes no code. AT-141.51 and AT-141.52 restate the C non-disclosure rule of DEC-58.1 and DEC-59.3.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that the preview cases keep the hidden task hidden. Check that no refreshed cell cites a test that proves less than its case.

## Edge cases
- `test_bk02_last_of_hundred_hidden` checks the two previews against one expected answer: `422` with the item reason `not_found`. So the two previews get the same status and body. It sends no write with a missing task ID, so AT-141.47 cites the packet 135 test.
- `test_bk02_replacement_hidden` sends the preview and the write for a hidden task and for a missing task ID. It removes X with no Y, as AT-141.48 and AT-141.52 state.
- AT-60.8 is a gap that no packet of this round proves. It stays a gap.
- AT-08.6 cites `test_only_author_edits` (`owner`). The `admin` parameter is an administrator, not another Contributor.

## Test guidance
- AC1, AC2, AC5 -> the catalogue check script of test plan 136.
- AC1, AC6 -> the row comparison of test plan 136 and `git diff --stat origin/main`.
- AC1, AC2 -> manual read of each cited test at `7fcc30c` against its case.
- AC3, AC4 -> manual read of AT-141.48, AT-145.8 and open items 14 and 38.

## Decision log
- 2026-12-27: the refreshed cells and the new cases cite main at `7fcc30c`. The other cells keep their commits.
- 2026-12-27: AT-107.17 stays a partial gap. The test reads no stored query data. Question G2.
- 2026-12-27: AT-130.11 and AT-130.13 cite the AT-130 tool, as DEC-55.6 states.
- 2026-12-27: AT-60.8 stays a gap. Packet 114 is outside the gap test packets of this round.
