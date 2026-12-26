# Increment 2 acceptance rerun on `9a86c0d` (TEST-01, section 10.5, step 4)

**Spec file:** `docs/specs/128-i2-acceptance-rerun.md`  
**Spec slug:** i2-acceptance-rerun  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- `docs/reviews/increment-2-acceptance.md`, section 10, lists 9 Increment 2 cases that are not Pass and not Deferred on `66f6ed9`:
  - AT-136.2, AT-136.3, AT-136.20 and AT-136.24 (Fail, board pending indicator)
  - AT-136.11 (Gap, optimistic feedback measurement)
  - AT-137.12 (Gap, risk/issue search)
  - AT-18.4 (Gap, combined text and link update)
  - AT-31.7 and AT-136.9 (Manual pending, screen reader session).
- Since then, these changes merged:
  - Packet 105 (PR #170) added the board pending indicator, the AT-136.11 measurement and the spec 063 focus fixes.
  - DEC-54 (packet 106, PR #169) deferred AT-137.12 to Increment 4 and stated that the 422 refusal meets AT-18.4.
- Section 10.5, step 4, asks for a short rerun of the changed cases on a new acceptance commit.
- David Tidey approved this packet on 2026-12-26.
- Goal: rerun the 9 cases and a regression check of the other Increment 2 cases on `9a86c0d` (merge of PR #188). Update the run record and the review record.
- Expected outcome: one current state for each of the 9 cases, and a list of what still blocks acceptance. This packet decides nothing. Acceptance is the decision of David.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records the execution state of the 9 changed cases on `9a86c0d`, and a regression check of the other cases |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Counts the child cases per state and lists every case that still blocks the rule |
| Increment 2 row: "Run the atomic I2 catalogue" | C | 06, section 2.3 | Reruns the changed cases on the new acceptance commit |
| DEC-37.2, DEC-37.16, DEC-47.11, DEC-47.13 | C | docs/requirements/07-decision-register.md, sections 5.16 and 5.26 | Gives evidence to the approver. Names the demo slice delivery that waits for acceptance. It accepts nothing |
| DEC-50.7, DEC-50.8 | C | 07, section 5.30 | Applies the rule that a partial test is no evidence. Keeps the screen reader cases Manual pending |
| DEC-54.1, DEC-54.2 | C | 07, section 5.33 | Records AT-137.12 as Deferred and AT-18.4 as Pass with the 422 refusal |
| UX-01 (feedback target) | P | docs/requirements/01-work-management.md, section 12 | Records the AT-136.11 numbers against the 100 ms target and the browsers that they cover |

The packet changes no requirement, no marker, no decision, no test and no code.

## Scope
In scope:
- `docs/reviews/increment-2-catalogue-run.md`: the changed rows, each with a dated "Rerun on `9a86c0d`" note, the counts, the runs and the regression check.
- `docs/reviews/increment-2-acceptance.md`: a new section 11, "Rerun on `9a86c0d`", and an updated section 10 that says what still blocks acceptance. Notes in sections 3.3 and 8.3 point to it.
- `docs/reviews/increment-2-manual-sessions.md`: a check of the M4 and M7 steps against the web source on `9a86c0d`. It adds the demo address and the controls that packet 105 changed.
- This spec, `docs/test-plans/128-i2-acceptance-rerun.md`, `.ai/pr-description/128-i2-acceptance-rerun.md`, `docs/changelog/unreleased/128-i2-acceptance-rerun.md` and `log/128-i2-acceptance-rerun.md`.

Out of scope / non-goals:
- Any change to code, tests, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, the decision register, other specs and `.github/`.
- The catalogue `docs/acceptance/increment-2-catalogue.md` (DEC-50.13).
- Increment 3 records.
- A fix of a failed test. A failure gets its result and its visible cause.
- The acceptance of David. A later DEC records it.

## Assumptions
- The worktree starts from `9a86c0d`. The packet changes no code or test. So each run on the worktree is a run on `9a86c0d`.
- The rows that do not change keep their evidence text of `66f6ed9`. The regression check confirms that each cited test is still present and still passes on `9a86c0d`.
- The run rules of the run record, section 3, stay. A test that proves less than the expected outcome gives a Gap, never a Pass (DEC-50.7, option C not selected).

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs:
  - the logs of `UV_NO_SYNC=1 make test` and `flock /dev/shm/pm-e2e.lock make e2e-dev` on the worktree
  - the test inventories of `9a86c0d`
  - DEC-54, and the spec, test plan and PR draft of packet 105.
- Outputs: the three review documents and the packet documents.
- Error handling: a cited test that fails in the full run runs alone once. The record gives both results. The packet does not fix it.

### States of the 9 cases
Each case gets one state of the run record, section 3: Pass, Fail, Manual pending, Gap or Deferred.
- A Vitest case is Pass when its test passes in `make test`.
- A Playwright case is Pass when its test passes in the local `make e2e-dev` run. The record also gives the `E2E` run on `9a86c0d`, or says that its result was not read.
- AT-136.11 gives the measured numbers against the UX-01 target of 100 ms.

## Acceptance criteria
- AC1: The run record names the rerun commit `9a86c0d`. It gives the counts of `make test` and `make e2e-dev`, and `CI` run 51923294016 and `E2E` run 51923294090 with their result or "not read".
- AC2: Each of the 9 cases has exactly one state on `9a86c0d`, with its evidence. AT-136.11 gives the measured numbers against the UX-01 target. The old state and evidence of `66f6ed9` stay visible in each changed row.
- AC3: The totals and the counts per parent add up to 435 Increment 2 cases. The `66f6ed9` counts stay as a "before" column.
- AC4: The regression check covers each test that the run record cites as Pass evidence. Each test is in the inventories of `9a86c0d` and passed in the runs. A renamed or moved test is cited by its real name. A failure is given with its result alone.
- AC5: The review record has a section "Rerun on `9a86c0d`" with the new counts. Section 10 says what still blocks acceptance, with the options that the documents allow and a recommendation. The record decides nothing.
- AC6: The manual sessions script has the screen reader steps of AT-31.7 (M4) and AT-136.9 (the M4 repeat of M7). Each control that a step names exists in the web source on `9a86c0d`. The script names the demo address `https://pm-demo.tidey.com`.
- AC7: The packet changes no file outside its scope. The catalogue does not change. The Markdown follows the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` run, with their results reported. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code. AT-18.4 describes an access check. A wrong state can hide a missing check, so the reviewer compares the state with the cited test and DEC-54.2.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The records hold no secret.
- Data exposure or privacy impact: none. The records hold synthetic names only.
- File system access impact: none.
- Network or external service impact: none. The runs use throwaway containers. No run connects to `pm_app_dev` or `pm_app_demo`. The packet reads two public GitHub run results read-only.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A measurement that covers fewer browsers than the requirement names: the case is a Gap with "Partial:", not a Pass.
- A deferral with the four DEC-37.2 fields: the case is Deferred. A deferral is not automatic acceptance.
- A decision that states that a refusal meets a case: the case is Pass with the test that proves the refusal.
- A manual case: an automated check does not replace the screen reader session (DEC-50.8).
- A cited test that fails under host load: it runs alone once, and the record gives both results.

## Test guidance
- AC1, AC2, AC3 -> the run record check in the test plan.
- AC4 -> the citation check of the test plan against the inventories and the run logs.
- AC5 -> the review checklist in the test plan.
- AC6 -> the control check of the test plan against `web/src/`.
- AC7 -> `git diff --stat 9a86c0d`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-26: AT-136.11 is a Gap with "Partial:". The UX-01 target applies on the supported browsers and devices of 04, section 6.2. The measurement covers Chromium at two sizes only. A partial test is no evidence (DEC-50.7).
- 2026-12-26: AT-18.4 is Pass. DEC-54.2 states that the `422 link_with_detail_change` refusal meets the case, and the cited test passes.
- 2026-12-26: AT-137.12 is Deferred. DEC-54.1 gives the four DEC-37.2 fields.
- 2026-12-26: only the changed rows of the run record get new evidence text. The other rows keep their `66f6ed9` text, and the regression check covers them.
