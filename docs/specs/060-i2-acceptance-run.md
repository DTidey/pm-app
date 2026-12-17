# Increment 2 acceptance run on one commit (TEST-01, DEC-47.10)

**Spec file:** `docs/specs/060-i2-acceptance-run.md`  
**Spec slug:** i2-acceptance-run  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-17

## Problem statement
- David Tidey approves Increment 2 (DEC-37.1). David chose this packet on 2026-12-17 as the first step to close Increment 2.
- The atomic catalogue `docs/acceptance/increment-2-catalogue.md` (packet 050) lists 442 child cases. Every case is "Not run". Its evidence cites main at `dfc61a1`.
- Since `dfc61a1`, packets 029, 030, 032, 033, 049 and 051 to 057 merged. Many cases still cite a packet number, not a test.
- The review record `docs/reviews/increment-2-acceptance.md` describes main at `6d66c84`. Its section 8 holds the items that DEC-47 answered.
- Goal: one current and complete evidence record for Increment 2 acceptance on one acceptance commit, `9f15750` (merge of PR #111).
- Expected outcome: David can see the state of each child case, each gate item and each open question in one place. This packet decides nothing.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records an execution state for each Increment 2 atomic child case |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Counts the child cases per state, so the approver can apply the rule |
| Increment 2 row: "Run the atomic I2 catalogue" | C | 06, section 2.3 | Runs the catalogue on the acceptance commit |
| DEC-47.10 | C | docs/requirements/07-decision-register.md, section 5.26 | Increment 2 acceptance runs the catalogue and records the results |
| DEC-47.11 | C | 07, section 5.26 | Playwright cases cite the `E2E` run on the acceptance commit |
| DEC-47.7 | C | 07, section 5.26 | Gives the manual session script for the AT-31 and AT-136 cases |
| DEC-37.1, DEC-37.2, DEC-37.16 | C | 07, section 5.16 | The record gives evidence to the approver and names each deferral. It accepts nothing |

The packet changes no requirement, no marker, no decision, no test and no code.

## Scope
In scope:
- `docs/reviews/increment-2-catalogue-run.md`, the run record: one table per parent, with counts per state.
- `docs/reviews/increment-2-acceptance.md`, updated to `9f15750`.
- `docs/reviews/increment-2-manual-sessions.md`, the manual session script for David.
- The header status line of `docs/acceptance/increment-2-catalogue.md`.
- This spec, `docs/test-plans/060-i2-acceptance-run.md`, `.ai/pr-description/060-i2-acceptance-run.md`, `CHANGELOG.md` and `log/changelog-2026-12-17.md`.

Out of scope / non-goals:
- Any change to code, tests, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`.
- The answers of David. Packet 061 records them as DEC-49.
- A fix of a failed test. A failure gets the state Fail with its visible cause.
- The files of packets 058 and 059. They run in parallel and are not on the acceptance commit.

## Assumptions
- The acceptance commit is `9f15750`. The worktree of this packet starts from it, and the packet changes no code or test. So a run on the worktree is a run on `9f15750`.
- David reported that GitHub `E2E` run 50048800750 passed on `9f15750`. This packet cannot read GitHub runs, because the run environment denies `gh`. The record states this.
- CI run 50048800568 was still running when David wrote the brief. The record gives its ID and says that this packet did not read its result.

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs: the catalogue, the test inventories of `9f15750`, the logs of `make test`, `make e2e-dev` and `make measure-at130` on the worktree.
- Outputs: the three review documents and the packet documents.
- Error handling: a test that fails on the acceptance commit gets the state Fail. The packet does not fix it.

### States of a child case
| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed on `9f15750`. A Playwright case also cites `E2E` run 50048800750 (DEC-47.11) |
| Fail | A cited test failed on `9f15750`. The row gives the failure |
| Manual pending | A manual session that David runs. The script is `docs/reviews/increment-2-manual-sessions.md` |
| Gap | No evidence on main. The row says what is missing, including "Partial:", "Contradicting:" and "Pending decision" |
| Deferred | A decision moves the case to a later increment. The row cites the decision |

## Acceptance criteria
- AC1: `docs/reviews/increment-2-catalogue-run.md` names the acceptance commit `9f15750`. It gives each run with its counts:
  - `make test`, `make e2e-dev` with its Playwright summary and `make measure-at130`
  - `E2E` run 50048800750, and CI run 50048800568 with its result or "not read".
- AC2: The run record has one table for each of the 45 parents of the catalogue, with the counts per state. Each of the 442 child cases has exactly one of the five states. The totals add up to 442.
- AC3: A Pass case cites tests that exist on `9f15750` and passed in the run. A Playwright Pass case names `E2E` run 50048800750. A Fail case cites the failure. A Gap case says what is missing. A Deferred case cites its decision.
- AC4: No case of the run record cites an unmerged packet as its evidence. The cases that cited packets 029, 030, 032, 033 or 049 cite the real tests, the packet 033 record or a manual session.
- AC5: The case texts of the catalogue do not change. Only its header status line changes, and it points at the run record.
- AC6: `docs/reviews/increment-2-acceptance.md` describes `9f15750`. It updates GATE-I2 and GATE-I2.P, the deferrals due at Increment 2 acceptance, each deliverable, each test with an Increment 2 part and section 7.2. Each gap of section 7.2 is closed with its packet and PR, or still open.
- AC7: Section 8 of the review record is the current list of items for the approver. It names the packets that closed the earlier items. It holds the five open questions of the brief. Each item gives facts, the options of the documents and a recommendation. The record decides nothing.
- AC8: `docs/reviews/increment-2-manual-sessions.md` gives exact steps and the expected outcome of each step for AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29. It has empty result fields: Pass or Fail, notes, date, browser and device.
- AC9: The run record names packets 058 and 059 as open PRs that are not on the acceptance commit, and the cases that they touch.
- AC10: The packet changes no file outside its scope. The Markdown files follow the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make precommit` and `make e2e-dev` pass. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code. Many cases describe access checks, so a wrong state can hide a missing check. The reviewer compares the Gap and Pass states with the cited tests.
- Input handling or injection risk: none.
- Secrets or credential handling: the manual script names the public development-only Dex users of README.md. It holds no secret.
- Data exposure or privacy impact: none. The records hold synthetic names only.
- File system access impact: none.
- Network or external service impact: none. The runs use throwaway containers. No run connects to `pm_app_dev`.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A case that cites a test and a packet: the run record cites the test and the real test of the packet.
- A test that proves only part of a case: the case is a Gap with "Partial:". It is never Pass.
- A case that waits for a decision (Q3 to Q6 of the catalogue): Gap, "Pending decision". No decision moves it, so it is not Deferred.
- A case with an "accepted for now" note (PM-34 A): Gap. PM-34 A is not a DEC, and it names no later increment.
- A Playwright case: the local `make e2e-dev` run and `E2E` run 50048800750 both count. The record cites the `E2E` run (DEC-47.11).

## Test guidance
- AC1, AC2, AC3, AC4 -> the run record check in the test plan.
- AC5 -> `git diff 9f15750 -- docs/acceptance/increment-2-catalogue.md` shows one changed line.
- AC6, AC7, AC9 -> the review checklist in the test plan.
- AC8 -> the manual script checklist in the test plan.
- AC10 -> `git diff --stat 9f15750`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-17: The run record is a new file in `docs/reviews/`. Reason: it records a run at one commit and decides nothing. The catalogue stays the input (spec 050, "Location of the catalogue").
- 2026-12-17: The catalogue header status line points at the run record. Reason: spec 050 says that the run adds results "to a copy or a record". A pointer adds no result to the catalogue, and every case keeps "Not run".
- 2026-12-17: A case is Pass only when its expected outcome is proven. A weaker test gives a Gap. Reason: spec 050, round 3: 06, 03 and 07 decide each expected outcome.
- 2026-12-17, round 2 (Codex review of `2d11708`): a Pass needs the whole scope of the expected outcome. A scope check of every Pass row changed 14 rows to Gap. Two rows stay Pass with more citations.
- 2026-12-17, round 4 (Codex review of `f3090e0`, David's answer PM-148 B): 5 more rows became Gap. The 403 cells of M5 are "Not reachable on the demo stack", with section 8, item 15.
- 2026-12-17, round 3 (Codex review of `8ea741c`): 13 more rows became Gap. Section 7.2 uses three states: Closed, Open and Moved. The parent counts cover the Increment 2 parts only (TEST-01).
- 2026-12-17, round 2: the manual results go in the packet 033 record (DEC-47.7). The manual script is a worksheet.
- 2026-12-17: Four read-only reviews mapped the 154 packet and gap cases to the tests on `9f15750`. A script checked that each citation exists in the test inventories of the commit.
