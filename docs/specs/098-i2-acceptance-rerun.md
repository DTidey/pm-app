# Increment 2 acceptance rerun on one commit (TEST-01, DEC-47.10, DEC-50.21)

**Spec file:** `docs/specs/098-i2-acceptance-rerun.md`  
**Spec slug:** i2-acceptance-rerun  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- David Tidey approves Increment 2 (DEC-37.1). Packet 060 ran the atomic Increment 2 catalogue on `9f15750`. DEC-50 answered the 15 items of that record.
- DEC-50.21 lists 7 rows of work before Increment 2 acceptance. Every row merged or ran:
  - Row 1: packet 074 (PR #124).
  - Row 2: packets 078 (PR #127) and 080 (PR #129).
  - Row 3: packets 071 (PR #123), 073 (PR #130) and 085 (PR #137).
  - Rows 4, 5 and 6: packets 070, 072 and 069 (batch PR #123).
  - Row 7: the AT-130 run on a quiet host, on `c9395f6`, after the fix packet 091 (PR #155).
- The run record and the review record still describe `9f15750`.
- Goal: the updated evidence on one new acceptance commit, `66f6ed9` (merge of PR #160). David can then decide Increment 2 acceptance (06, section 2.1, "Feature acceptance").
- Expected outcome: one current record of each child case, each gate item, each condition and each open item. This packet decides nothing.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records an execution state for each Increment 2 atomic child case on `66f6ed9` |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Counts the child cases per state and lists every case that blocks the rule |
| Increment 2 row: "Run the atomic I2 catalogue" | C | 06, section 2.3 | Runs the catalogue on the new acceptance commit |
| DEC-47.10, DEC-47.11 | C | docs/requirements/07-decision-register.md, section 5.26 | Records the catalogue results. Playwright cases cite the local run and the `E2E` run on the commit |
| DEC-50.1 to DEC-50.21 | C | 07, section 5.30 | Records the state of each answer and of each row of the DEC-50.21 table |
| DEC-50.18 | C | 07, section 5.30 | Records the quiet-host AT-130 run as the acceptance evidence of AT-130.1 |
| DEC-37.1, DEC-37.2, DEC-37.16, DEC-47.13 | C | 07, sections 5.16 and 5.26 | Gives evidence and options to the approver. Names the demo slice delivery that waits for acceptance. It accepts nothing |

The packet changes no requirement, no marker, no decision, no test and no code.

## Scope
In scope:
- `docs/reviews/increment-2-catalogue-run.md`: the run on `66f6ed9`, with the `9f15750` counts as a "before" column.
- `docs/reviews/increment-2-acceptance.md`: updated to `66f6ed9`, with a new section 10, "Decision for David".
- `docs/reviews/live-acceptance-measurement.md`: a new section 20 with the two quiet-host AT-130 runs of DEC-50.18.
- This spec, `docs/test-plans/098-i2-acceptance-rerun.md`, `.ai/pr-description/098-i2-acceptance-rerun.md`, `docs/changelog/unreleased/098-i2-acceptance-rerun.md` and `log/098-i2-acceptance-rerun.md`.

Out of scope / non-goals:
- Any change to code, tests, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`.
- The catalogue `docs/acceptance/increment-2-catalogue.md` (DEC-50.13).
- A new AT-130 run. The packet copies the numbers of the quiet-host run of Hermes.
- A fix of a failed or missing test. A failure gets the state Fail with its visible cause.
- The answers of David.

## Assumptions
- The acceptance commit is `66f6ed9`. The worktree of this packet starts from it, and the packet changes no code or test. So a run on the worktree is a run on `66f6ed9`.
- Hermes ran `make measure-at130` on `c9395f6` on 2026-12-23 at 23:01 UTC, on a quiet host. The result file is `e2e/test-results/2570a4ac191e/at130-result.json` in the checkout of David. The earlier run `bf4f2c972f90` on `85bf841` was an invalid sample.
- `c9395f6` and `66f6ed9` differ by packet 097 only. `git diff --stat c9395f6 66f6ed9` checks it.
- The run environment denies `gh`. So the packet cannot read `E2E` run 51535966591 and `CI` run 51535966795 on `66f6ed9`. Hermes reports their results in the PR.

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs:
  - the catalogue and the run record of packet 060
  - the test inventories of `66f6ed9` and the logs of `make test` and `make e2e-dev` on the worktree
  - the two AT-130 result files
  - the specs, test plans and PR drafts of packets 069 to 097.
- Outputs: the three review documents and the packet documents.
- Error handling: a test that fails on the acceptance commit gets the state Fail. The packet does not fix it.

### States of a child case
| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed on `66f6ed9`. A Playwright case cites the local `make e2e-dev` run and `E2E` run 51535966591. A manual case cites the session result of DEC-50.8 |
| Fail | A cited test or measurement fails on `66f6ed9`. A `test.fails` mark that records missing behaviour counts as Fail |
| Manual pending | A manual session that David runs |
| Gap | No evidence on main for the whole expected outcome |
| Deferred | A decision defers the evidence with the four DEC-37.2 fields. The row cites the decision |
| Out of Increment 2 | A decision moves the case to a later increment or removes it. The case leaves the Increment 2 count. The row cites the decision |

## Acceptance criteria
- AC1: The run record names the acceptance commit `66f6ed9`. It gives the counts of `make test`, `make e2e-dev` and the quiet-host AT-130 run. It gives `E2E` run 51535966591 and `CI` run 51535966795 with their result or "not read".
- AC2: Each of the 442 child cases has exactly one state. AT-130.11 to AT-130.13, AT-95.12 to AT-95.14 and AT-111.8 are Out of Increment 2, with DEC-50.3, DEC-50.4 and DEC-50.5. AT-108.33 is Deferred (DEC-50.10). AT-136.8 and AT-136.29 are Deferred (DEC-50.8). The counts per parent and the totals add up, and the `9f15750` counts stay as a "before" column.
- AC3: A Pass case cites tests that exist on `66f6ed9` by their real names, and they passed in the run. A Fail case gives the cause. A Gap case says what is missing. A Deferred or Out of Increment 2 case cites its decision.
- AC4: The case texts of the catalogue do not change. The catalogue file does not change.
- AC5: The review record describes `66f6ed9`. It updates these parts:
  - section 1 with the packets merged after `9f15750`, and the section 3.3 counts
  - sections 4.1 and 4.2, with each closing packet and PR
  - sections 5, 6 and 7.2. Each gap of section 7.2 is closed with its packet and PR, or still open.
- AC6: Section 8 of the review record closes the items that merged packets closed. Each open item gives facts, the options of the documents and a recommendation. The record decides nothing.
- AC7: The live measurement record has a new section with both quiet-host AT-130 runs of DEC-50.18. It states that `c9395f6` and `66f6ed9` differ only by packet 097, which does not touch the paint path.
- AC8: The review record ends with "Decision for David". It lists every case that blocks the feature acceptance rule and the options that the documents allow, and it recommends one. It names DEC-37.16 and DEC-47.13.
- AC9: The packet changes no file outside its scope. The Markdown files follow the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` pass. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code. Many cases describe access checks, so a wrong state can hide a missing check. The reviewer compares the states with the cited tests.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The records hold no secret.
- Data exposure or privacy impact: none. The records hold synthetic names only.
- File system access impact: none.
- Network or external service impact: none. The runs use throwaway containers. No run connects to `pm_app_dev` or `pm_app_demo`.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A `test.fails` case records behaviour that is missing. The case is Fail, not Pass and not Gap.
- A cited test that a later packet renamed or changed: the record cites the current name and says what changed.
- A cited test whose new body asserts another rule: the case is a Gap with "Changed rule:".
- A manual case: the session result of DEC-50.8 counts. An automated check of packet 063 does not replace a screen reader session.
- A case that rests on a manual session of DEC-50.8 keeps its Pass when its automated check fails under host load and passes alone. The row gives both results. The run record, section 3, "Rules of this run", states the rule. It applies to AT-31.2 and AT-136.1.
- The AT-130 run is on `c9395f6`, not on `66f6ed9`. The record gives the diff between the two commits.

## Test guidance
- AC1, AC2, AC3 -> the run record check in the test plan.
- AC4 -> `git diff 66f6ed9 -- docs/acceptance/increment-2-catalogue.md` is empty.
- AC5, AC6, AC8 -> the review checklist in the test plan.
- AC7 -> the AT-130 checklist in the test plan.
- AC9 -> `git diff --stat 66f6ed9`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-24: the 7 cases that DEC-50.3, DEC-50.4 and DEC-50.5 move get the state "Out of Increment 2", not Deferred. Reason: they leave the Increment 2 count, and no DEC-37.2 deferral fields apply to them.
- 2026-12-24: the four `test.fails` cases of packet 080 (AT-136.2, AT-136.20, AT-136.24, AT-136.3) are Fail. Reason: each test shows that the board lacks the expected pending indicator. That is a result that contradicts the expected outcome, not missing evidence.
- 2026-12-24: AT-18.4 is a Gap with "Changed rule:". Reason: packet 077 changed the cited test to assert a `422` refusal before the link check. Whether the refusal meets the C case is a question for David (review record, section 8.3, item 5).
- 2026-12-24: the AT-130 cases cite the quiet-host run `2570a4ac191e` on `c9395f6`. Reason: DEC-50.18 names that run as the acceptance evidence. Only packet 097 differs, and it changes no file of the paint path or the live hub.
