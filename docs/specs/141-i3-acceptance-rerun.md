# Increment 3 acceptance rerun

**Spec file:** `docs/specs/141-i3-acceptance-rerun.md`  
**Spec slug:** i3-acceptance-rerun  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-28

## Problem statement
- Packet 118 ran the Increment 3 catalogue on the acceptance commit `c702e18`. It found 548 cases: 448 Pass, 5 Manual pending and 95 Gap.
- Packet 140 recorded the manual sessions S1 to S5 of David Tidey, run on `733ab54`. All five passed.
- Packets 117 to 140 merged after `c702e18`. Packet 118 is the first run itself. They closed the gaps, answered Q1 to Q7 and other items (DEC-55, DEC-56, DEC-58 and DEC-59), and added the parents AT-140 to AT-145.
- The catalogue `docs/acceptance/increment-3-catalogue.md` now holds 671 cases of 57 parents.
- Section 10 of `docs/reviews/increment-3-acceptance.md` asks for a short rerun on a new acceptance commit. The rerun gives the states for the decision of David.
- Goal: run the current catalogue on the new acceptance commit `ac06552` (merge of PR #204), and update both review records.
- Expected outcome: each of the 671 cases has one state on `ac06552`. The acceptance record shows what still blocks the feature acceptance rule, and the items that David must still answer.
- This packet decides nothing. Acceptance is the decision of David. A later DEC packet records it.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records the execution state of each Increment 3 child case on `ac06552` |
| 06 section 2.1, feature acceptance | C | docs/requirements/06-delivery-and-acceptance.md | Evaluates the rule again on the new counts |
| 06 section 2.2, entry conditions | C | docs/requirements/06-delivery-and-acceptance.md | Evaluates the entry conditions again |
| 06 section 2.3, Increment 3 row | C | docs/requirements/06-delivery-and-acceptance.md | Gives the state of each deliverable where it changed |
| DEC-37.2 | C | docs/requirements/07-decision-register.md | Applies the deferral rule. No case is Deferred |
| DEC-45.15 | C | docs/requirements/07-decision-register.md | Gives the state of the replacement gates of Increment 3 |
| DEC-47.7, DEC-47.11 | C | docs/requirements/07-decision-register.md | AT-31 comment journey in Increment 3. Playwright cases cite the `E2E` run |
| DEC-50.3, DEC-52.16 | C | docs/requirements/07-decision-register.md | AT-130 samples in Increment 3. The approved plan of spec 065, row I3-23 |
| DEC-55, DEC-56, DEC-58, DEC-59 | C | docs/requirements/07-decision-register.md | Records the answered questions and items |

The packet changes no requirement, no marker, no decision, no test, no catalogue and no code.

## Scope
In scope:
- A full catalogue run on `ac06552`. It uses `make test` with a JUnit report, `make e2e-dev`, the web build and the no-eval check. It also uses the test inventories and a citation script.
- `docs/reviews/increment-3-catalogue-run.md`: a new section "Rerun on `ac06552`".
- `docs/reviews/increment-3-acceptance.md`: a new section "Rerun on `ac06552`", and an update of section 10 that keeps the old text.
- This spec, `docs/test-plans/141-i3-acceptance-rerun.md`, `.ai/pr-description/141-i3-acceptance-rerun.md`, `docs/changelog/unreleased/141-i3-acceptance-rerun.md` and `log/141-i3-acceptance-rerun.md`.

Out of scope / non-goals:
- Any change to code, tests, the catalogue (`docs/acceptance/`), `docs/requirements/`, `docs/adr/` and `.github/`.
- Increment 2 records and records of later increments.
- The acceptance decision. A later DEC packet records it.
- A fix of a gap or of a failed test. A gap or a failure is a fact for the record.

## Assumptions
- The worktree starts from `ac06552`. The packet adds only Markdown files, so each run on the worktree is a run on `ac06552`.
- The five manual cases stay Pass from the sessions of David on `733ab54`. No file under `api`, `web`, `e2e` or `tests` changes between `733ab54` and `ac06552`.
- The host runs other jobs at the same time. So no run of this packet is a quiet-host run.

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs: the catalogue on `ac06552`, the run logs, the inventories and the GitHub runs `CI` 52363998563 and `E2E` 52363998527.
- Outputs: the two updated review records and the packet documents.
- Error handling: if a count does not reconcile, or a requirement contradicts the code on main, the packet stops and reports it.

## Acceptance criteria
- AC1: The run record has a section "Rerun on `ac06552`". It gives the run table with each run, its command and its result. It gives the new totals and the counts per catalogue section and per parent. It gives every case row that changed state or evidence, with a dated note.
- AC2: A script gives each of the 671 cases one state: Pass, Fail, Manual pending, Gap or Deferred. A Playwright case that waits for an unreadable `E2E` result gets "`E2E` evidence open", with the reason. A script recounts every total. The totals match the tables of both records.
- AC3: A script checks that every test citation of the current catalogue is in the pytest, Vitest and Playwright inventories of `ac06552`. A cited test that failed ran alone once, and the record gives both results.
- AC4: The record gives the output of `git diff --stat 733ab54 ac06552 -- api web e2e tests`. The five manual cases stay Pass.
- AC5: The acceptance record has a section "Rerun on `ac06552`". It evaluates the entry conditions and the feature acceptance rule again. It gives the deliverables that changed and the measurements that a later packet changed. It gives the state of Q1 to Q7, of items 9 to 32 and of N1 to N6.
- AC6: Section 10 of the acceptance record says what still blocks the feature acceptance rule. It lists the items that David must still answer, each with options and a recommendation. The old text stays visible.
- AC7: The record gives the state of `CI` run 52363998563 and `E2E` run 52363998527 as read. If a result was not read, the record says so.
- AC8: The packet changes no file outside its scope. The Markdown files obey the documentation style of AGENTS.md. The checks `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev` and `validate_pr.py` pass.

## Security considerations
- Auth/authz impact: none. The packet changes no code.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The records name no password or token.
- Data exposure or privacy impact: none. The records hold test names, counts and the name of the approver.
- File system access impact: none. Scratch files stay in `/dev/shm/p141` on the run host.
- Network or external service impact: the packet reads two public GitHub run results, read-only. It does not connect to `pm_app_dev` or `pm_app_demo`.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A cited test was renamed or moved after the catalogue cell: the record cites the real name on main and says so.
- A test fails once and passes alone: the record gives both results. The case is Fail only if the cited test fails on the acceptance commit.
- The manual cases ran on an earlier commit than the acceptance commit: the record gives the diff that shows no code or test change.
- A GitHub run is still in progress: the record gives the run ID and says that the result was not read.
- AT-130.11 and AT-130.13 take their result from a quiet-host run (catalogue open item 7). The record does not count a shared-host run as that run.

## Test guidance
- AC1, AC2 -> the recount script and the run record checklist in the test plan.
- AC3 -> the citation script in the test plan.
- AC4 -> the `git diff --stat` command.
- AC5, AC6, AC7 -> the acceptance record checklist in the test plan.
- AC8 -> `git diff --stat origin/main`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-28: the rerun adds new sections. It keeps the `c702e18` text of both records and marks it as the first run.
- 2026-12-28: AT-130.11 and AT-130.13 keep the state that a quiet-host run gives. The packet log `log/141-i3-acceptance-rerun.md` gives the reasoning.
- 2026-12-28: `E2E` run 52363998527 failed, and its log needs a sign-in. The state values of the run record have no value for a local pass with an unknown `E2E` failure. AC2 adds "`E2E` evidence open" for these cases, so the record does not guess.
