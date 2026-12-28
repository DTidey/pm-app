# Record the Increment 3 manual session results

**Spec file:** `docs/specs/140-i3-manual-results.md`  
**Spec slug:** i3-manual-results  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-28

## Problem statement
- Packet 118 wrote the session script `docs/reviews/increment-3-manual-sessions.md` for the five manual cases of catalogue section 12.
- The run record `docs/reviews/increment-3-catalogue-run.md` shows these five cases as "Manual pending".
- David Tidey ran the five sessions on the demo on 2026-12-28. David reported the results in chat.
- Goal: record the results exactly as David gave them, and update the states and counts of the run record.
- Expected outcome: AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 are Pass. No case is Manual pending.
- This packet decides nothing. The Increment 3 acceptance decision is a later packet.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Records the execution state of the five manual child cases of AT-31 |
| DEC-11 | C | docs/requirements/07-decision-register.md | Records the keyboard and simple pointer sessions S1 to S4 of AT-31 |
| SC-08 | C | 06, AT-31 | Records the keyboard and simple pointer results of the comment journey |
| KX-10 | C | 06, AT-31 | Records the no-drag results of sessions S3 and S4 |
| UX-01 | P | 06, AT-31 | Records the screen reader result of session S5 |

The packet changes no requirement, no marker, no decision, no test and no code.

## Scope
In scope:
- `docs/reviews/increment-3-manual-sessions.md`: the session fields, each step result, the run table of S5, the Results table and the status line.
- `docs/reviews/increment-3-catalogue-run.md`: the states of the five cases, the counts of section 4, the AT-31 count line and section 5.2.
- This spec, `docs/test-plans/140-i3-manual-results.md`, `.ai/pr-description/140-i3-manual-results.md`, `docs/changelog/unreleased/140-i3-manual-results.md` and `log/140-i3-manual-results.md`.

Out of scope / non-goals:
- Any change to code, tests, the API, migrations, dependencies, `docs/requirements/`, `docs/adr/` and `.github/`.
- The state of any other case.
- `docs/reviews/increment-3-acceptance.md` and the Increment 3 acceptance decision. A later packet updates them.
- Any notes, speech text or evidence that David did not give.

## Assumptions
- The session script allows the acceptance commit `c702e18` or a later commit of main. David ran the sessions on `733ab54`, a later commit of main.
- David gave no note for a step. Each notes cell says "Run by David Tidey, 2026-12-28. No notes."
- David gave no NVDA speech text. David reported that no announcement moved the focus or interrupted the input.

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs: the results that David reported on 2026-12-28:
  - S1 (AT-31.10), S2 (AT-31.11), S3 (AT-31.12) and S4 (AT-31.13): every step Pass.
  - S5 (AT-31.17): runs 1, 2 and 3 Pass.
  - Session fields: date 2026-12-28, commit `733ab54`, Microsoft Edge 159.0.4402.78 in browsers A and B, two Windows 11 machines, NVDA 2026.3.3.
- Outputs: the two updated review documents and the packet documents.
- Error handling: if a count does not reconcile, the packet stops and reports it.

## Acceptance criteria
- AC1: The session script holds the session fields, a Pass in each step Result cell, the S5 run table and the Results table. Each value is exactly as David reported it. Its status line is "Run on 2026-12-28 by David Tidey. All five sessions pass".
- AC2: In the run record, AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 are Pass. Each row cites its session, run by David Tidey on 2026-12-28 on `733ab54`, and keeps its Partial text.
- AC3: A script recounts the case rows of section 9 of the run record. The counts match table 4.1, table 4.2, table 4.3 and the AT-31 count line. The total stays 548.
- AC4: The run record says in one sentence that the manual cases ran on `733ab54`, a later commit of main than the acceptance commit. Section 5.2 lists no Manual pending case.
- AC5: Catalogue section 12 has no status or result field, so `docs/acceptance/increment-3-catalogue.md` does not change.
- AC6: The packet changes no file outside its scope. The Markdown files obey the documentation style of AGENTS.md. The checks `make lint`, `make test`, `make security` and `make changelog-check` pass. The `make e2e-dev` run passes, apart from one intermittent test that passes alone (refer to Checks). The script `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The records name no password.
- Data exposure or privacy impact: none. The records hold synthetic user names and the name of the approver.
- File system access impact: none.
- Network or external service impact: none. The packet does not connect to the demo or to `pm_app_dev` or `pm_app_demo`.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- The sessions ran on a later commit than the acceptance commit. The run record says so, and the other cases keep their commit `c702e18`.
- S5 asks for the NVDA speech. David gave no speech text, so the record does not invent one.
- The Partial text of each case stays. It names the automated check, which alone does not make a case Pass.

## Test guidance
- AC1 -> the session checklist in the test plan.
- AC2, AC3, AC4 -> the recount script and the run record checklist in the test plan.
- AC5 -> `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` is empty.
- AC6 -> `git diff --stat origin/main`, the style check, the make targets and `validate_pr.py`.

## Decision log
- 2026-12-28: the rule "A manual case keeps Manual pending" of the run record now ends with "until its session passes". The old text contradicted the five Pass rows.
- 2026-12-28: section 5.2 keeps its heading and its table of partial checks, with a Result column. The section now states that no case is Manual pending.
- 2026-12-28: `docs/reviews/increment-3-acceptance.md` still shows 5 Manual pending cases. The brief limits this packet to the two review files, so the later acceptance packet updates it.
