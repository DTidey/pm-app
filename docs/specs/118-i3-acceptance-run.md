# Increment 3 acceptance run on one commit (TEST-01, I3-23)

**Spec file:** `docs/specs/118-i3-acceptance-run.md`  
**Spec slug:** i3-acceptance-run  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- David Tidey approves Increment 3. Spec 065 is the approved Increment 3 plan (DEC-52.16). Its build plan row I3-23 runs the catalogue and records the evidence.
- Packet 115 wrote the atomic Increment 3 catalogue `docs/acceptance/increment-3-catalogue.md`. Every one of its 548 child cases is Not run.
- Every build packet I3-01 to I3-22 is on main. Packets 114 and 116 merged after the catalogue.
- Goal: one evidence record for Increment 3 acceptance on one acceptance commit, `c702e18` (merge of PR #180, packet 114).
- Expected outcome:
  - a state for each child case
  - a review record with the gate status and the items for the approver
  - a manual session script.
- This packet decides nothing.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records an execution state for each Increment 3 atomic child case on `c702e18` |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Counts the child cases per state and lists every case that blocks the rule |
| Increment 3 row | C / P | 06, section 2.3 | Gives the evidence state of each deliverable of the row |
| DEC-47.11 | C | docs/requirements/07-decision-register.md, section 5.26 | Playwright cases cite the local run and the `E2E` run on the commit |
| DEC-45.15 | C | 07, section 5.24 | Gives the state of the team board parts that DEC-45.15 moves to Increment 3 acceptance |
| DEC-50.3, DEC-50.4 | C | 07, section 5.30 | Records the AT-130 and AT-95 cases that DEC-50 moves to Increment 3 |
| DEC-52.16 | C | 07, section 5.31 | Follows the build plan and the acceptance mapping of spec 065 |
| Write response | C | docs/requirements/04-non-functional-and-operations.md, section 5 | Reports the CF-10 lock window of packets 112 and 114. It accepts nothing |

The packet changes no requirement, no marker, no decision, no test and no code.

## Scope
In scope:
- `docs/reviews/increment-3-catalogue-run.md` (new): the state of each catalogue case on `c702e18`.
- `docs/reviews/increment-3-acceptance.md` (new): the gate status, the deliverables, the parents, the measurements, the gaps by proposed closing packet and the items for the approver.
- `docs/reviews/increment-3-manual-sessions.md` (new): the session script of the manual cases of catalogue section 12, for the demo.
- This spec, `docs/test-plans/118-i3-acceptance-run.md`, `.ai/pr-description/118-i3-acceptance-run.md`, `docs/changelog/unreleased/118-i3-acceptance-run.md` and `log/118-i3-acceptance-run.md`.

Out of scope / non-goals:
- Any change to code, tests, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`.
- Any change to the catalogue. Spec 115 does not allow a later packet to edit it, so its header status line also stays unchanged.
- A fix of a failed or missing test. A failure gets the state Fail with its visible cause.
- A new AT-130 or `make measure-fields` run. No tool on main samples the team board or two-board changes.
- Packet 117. It runs at the same time and is not on the acceptance commit.
- The answers of David.

## Assumptions
- The worktree of this packet starts from `c702e18`, and the packet changes no code or test. So a run on the worktree is a run on `c702e18`.
- The catalogue cites tests at `db2de8c`. Packets 115, 116 and 114 merged after it. The run record names each cited test that changed.
- The brief of this packet states that David accepted the CF-10 wait on large fields on 2026-12-25. No DEC records it yet.

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs:
  - the catalogue of packet 115, spec 115 and its test plan
  - the test inventories of `c702e18` and the logs of `make test` and `make e2e-dev` on the worktree
  - the measurement records of packets 112 and 114
  - the specs, test plans and PR drafts of packets 075 to 116.
- Outputs: the three review documents and the packet documents.
- Error handling: a test that fails on the acceptance commit gets the state Fail. The packet runs it again alone once and records both results. The packet does not fix it.

### States of a child case
| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed on `c702e18`. A Playwright case cites the local `make e2e-dev` run and `E2E` run 51808712067 |
| Fail | A cited test fails on `c702e18`. The row gives the cause that the log shows |
| Manual pending | A manual session that David runs: `docs/reviews/increment-3-manual-sessions.md` |
| Gap | No evidence on main for the whole expected outcome |
| Deferred | A decision defers the evidence of the case. The row cites the decision |

## Acceptance criteria
- AC1: The run record names the acceptance commit `c702e18`. It gives the counts of `make test` and `make e2e-dev`. It gives `CI` run 51808712030 and `E2E` run 51808712067 with their result or "not read".
- AC2: Each of the 548 child cases has exactly one state of the five. The counts per parent, per catalogue section and in total add up to 548.
- AC3: A Pass case cites tests that exist on `c702e18` by their real names, and they passed in the run. A Fail case gives the cause. A Gap case says what is missing. A Deferred case cites its decision. A case whose evidence changed since `db2de8c` says so.
- AC4: The catalogue file does not change.
- AC5: The review record gives the Increment 3 gate status and each deliverable of the 06 Increment 3 row. It gives each parent with its counts. It gives the measurement results of AT-130, FIX-02 and the CF-10 lock window.
- AC6: The review record groups the gaps by a proposed closing packet. It gives the catalogue questions Q1 to Q7 with their facts, options and recommendation, unchanged in meaning, and every other open item. It decides nothing.
- AC7: The manual session script covers each manual case of catalogue section 12. Each step has an expected outcome and empty result fields. The script has the Increment 2 session fields.
- AC8: The packet changes no file outside its scope. The Markdown files follow the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` pass. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code. Many cases describe access checks, so a wrong state can hide a missing check. The reviewer compares the states with the cited tests.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The records hold no secret. The session script names no password.
- Data exposure or privacy impact: none. The records hold synthetic names only.
- File system access impact: none.
- Network or external service impact: none. The runs use throwaway containers. No run connects to `pm_app_dev` or `pm_app_demo`. The packet reads two public GitHub run records.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A cited test that a later packet changed: the record cites the current name and says what changed.
- A gap that a test of a later packet closes: the case is Pass with "(updated)" and names the packet.
- A Playwright case needs the `E2E` run on the commit (DEC-47.11). If the record cannot read the run, it says so.
- A manual case has a partial automated check. The automated check alone does not make it Pass.
- A part that section 10 of the catalogue places in a later increment gives no case. The review record lists these parts and does not count them.

## Test guidance
- AC1, AC2, AC3 -> the run record check in the test plan.
- AC4 -> `git diff c702e18 -- docs/acceptance/increment-3-catalogue.md` is empty.
- AC5, AC6 -> the review checklist in the test plan.
- AC7 -> the session checklist in the test plan.
- AC8 -> `git diff --stat c702e18`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-25: the packet file stem is `118-i3-acceptance-run`, after the branch name and the scope of the job. The commit section of the brief named `118-cf10-field-change-job`. That slug belongs to the CF-10 packets and does not describe this packet.
- 2026-12-25: the catalogue header stays unchanged. Spec 115 does not allow a later packet to edit the catalogue, and the brief allows the edit only if spec 115 allows it.
- 2026-12-25: no case is Deferred. Section 10 of the catalogue already holds the parts of later increments, and they give no case. No DEC defers an Increment 3 case.
- 2026-12-25: AT-60.8 is Pass with "(updated)". Packet 114 added `test_job_entries_removal_to_empty`, which reads one job entry for each changed task of a multi-select removal to empty.
