# Atomic Increment 2 catalogue (TEST-01, DEC-47.10)

**Spec file:** `docs/specs/050-i2-atomic-catalogue.md`  
**Spec slug:** i2-atomic-catalogue  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-13

## Problem statement
- The Increment 2 row of 06-delivery-and-acceptance, section 2.3, says "Run the atomic I2 catalogue". Main has no catalogue.
- Feature acceptance (06, section 2.1, C) says: "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- The review record `docs/reviews/increment-2-acceptance.md` works at the parent level. Its section 8, item 9, names the gap.
- DEC-47.10 (C) answers item 9: a docs packet derives the Increment 2 atomic child cases from 06 and 03 before acceptance.
- Goal: one catalogue of atomic child cases for every Increment 2 parent test and test part.
- Expected outcome: Increment 2 acceptance can run the catalogue case by case and record one result for each case. This packet runs nothing and records no result.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Splits the Increment 2 parents into child cases. Each case has basis, setup, action, one expected outcome, source requirements and execution state "Not run" |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Maps every child case to Increment 2, so that the acceptance run can count child cases |
| Increment 2 row (DEC-14, DEC-31.1) | C | 06, section 2.3 | Supplies the "atomic I2 catalogue" that the row names. The run itself is not in this packet |
| DOC-01, DEV-03 (atomic cases derive from 06) | C | 06, sections 3 and 4 | The catalogue derives from 06 and 03. It is a derived document and holds no new rule |
| DEC-47.10 | C | docs/requirements/07-decision-register.md, section 5.26 | The docs packet that DEC-47.10 asks for |
| DEC-47.4, DEC-47.5, DEC-47.7, DEC-45.15, DEC-42.3, DEC-44.9, DEC-46.4 | C | 07, section 5 | The catalogue lists the parts that these decisions move to a later increment |
| DEC-47.11 | C | 07, section 5.26 | Playwright cases name a recorded `E2E` run on the acceptance commit as their evidence |

The packet changes no requirement, no marker, no decision and no test text.

## Scope
In scope:
- `docs/acceptance/increment-2-catalogue.md`, the catalogue:
  - the rules of the catalogue and the setups
  - the child cases of every Increment 2 parent of the 06 index, section 5.2
  - the child cases of the 03 access tests that another document ties to Increment 2
  - the coverage tables: parents, deferred parts, gaps and cases that wait for an unmerged packet
  - open items, and the questions for David.
- This spec, `docs/test-plans/050-i2-atomic-catalogue.md` and `.ai/pr-description/050-i2-atomic-catalogue.md`.
- `CHANGELOG.md` and `log/changelog-2026-12-13.md`.

Out of scope / non-goals:
- Any edit to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs, `.github/`, code or tests.
- Running a test, or recording a result. Every case has the execution state "Not run".
- New tests. A case with no test on main and no planned packet is a gap. This packet does not invent a test for it.
- The answers to the questions for David. A later DEC packet records them.

## Location of the catalogue
Decision: `docs/acceptance/increment-2-catalogue.md`.

Reasons:
- DOC-01 and DEV-03 name "atomic acceptance cases" as a derived item, separate from the requirement documents. So the catalogue is not in `docs/requirements/`.
- `docs/reviews/` holds records of a review at one commit. A review record "decides nothing" and keeps its facts. The catalogue is an input that the acceptance run uses, and that run adds results to a copy or a record. So the catalogue is not a review record.
- `docs/test-plans/` holds one test plan for each packet, with the packet prefix. The catalogue is for one increment, not for one packet.
- A new folder gives one place for the catalogues of later increments, for example `increment-3-catalogue.md`.
- `.gitattributes` marks `docs/reviews/**` as `-text`. The new folder uses the default `text=auto eol=lf`, like the specs. No change to `.gitattributes` or `tests/test_repo_config.py` is necessary.

Options considered:
- A. `docs/acceptance/increment-2-catalogue.md` (recommended, selected).
- B. `docs/reviews/increment-2-catalogue.md`. Rejected, because a review record describes one commit and decides nothing.
- C. A new section in 06. Rejected, because 06 is the source, and DEC-47.10 asks for a derived document.

## How the catalogue derives the cases

### Which parents are in Increment 2
- 06 parents: every row of the 06 index (section 5.2) whose planned increment column names 2. There are 22 rows. The index note in brackets gives the parts that come later.
- 03 parents: the 06 index shows "—" for 03 tests, and 03 has no increment column. The catalogue applies the TEST-01 rule: "Each atomic child case is mapped to the first increment that delivers both its feature and its fixture data." The catalogue takes the 22 access tests of the review record, section 6.2. Each one has a source that ties a part to Increment 2:
  - a replacement gate (DEC-37.8, DEC-37.9 as revised by DEC-47.2, DEC-37.11, DEC-37.13, DEC-45.15)
  - DEC-45, build-plan condition 4, or the spec 025 acceptance mapping
  - the acceptance mapping of a merged spec or test plan
  - DEC-42.2 and DEC-47.1 for the project-link change (AT-17, AT-18, AT-105).

### How a parent splits into child cases
- One bullet or sentence of the parent gives one or more cases. A sentence with two outcomes gives two cases.
- A case has one expected outcome. A case can name more than one actor only when the outcome is the same for each actor, for example "each request gets 404".
- A part that a decision or the index places in a later increment gives no case. The deferred table lists it with its source.
- The basis of a case is the marker of the parent part that it comes from, with the source that the parent names. A P part gives a P case.

### Planned evidence
- An existing test on main at `dfc61a1`: `file::test` for pytest, or the file and the test title in quotes for Vitest and Playwright.
- A packet that is not on main: packets 029, 030, 032 and 033 (spec 025, "Build plan") and packet 049 (DEC-47.6, test-only).
- "Manual": a recorded manual session, for example the packet 033 record (DEC-47.7).
- "Gap": no test on main and no planned packet. The gap table lists each one.
- Playwright cases: a recorded `E2E` workflow run on the acceptance commit (DEC-47.11).

## Acceptance criteria
- AC1: `docs/acceptance/increment-2-catalogue.md` exists. Its parent coverage table lists the 22 parents of the 06 index whose planned increment names 2. Each parent maps to at least one child case.
- AC2: The catalogue states the rule that selects the 03 access tests. Its parent coverage table lists the 23 access tests of that rule (the 22 of the review record and AT-22), each with its source. Each one maps to at least one child case.
- AC3: Each child case has eight fields:
  - an ID of the form `AT-nn.k`
  - basis (C or P, with its source), setup and action
  - one expected outcome and the source requirements
  - planned evidence and the execution state "Not run".
- AC4: Each child case has exactly one expected outcome. No case records a result other than "Not run".
- AC5: A deferred-parts table lists each parent part that the index or a decision places in a later increment. Each row names the later increment and the source.
- AC6: A gap table lists every child case whose planned evidence is "Gap". The catalogue invents no test.
- AC7: Each case that waits for an unmerged packet (029, 030, 032, 033 or 049) names the packet. A table counts these cases for each packet.
- AC8: Each test that the catalogue cites as existing evidence exists on main: each pytest `file::test`, each Vitest title and each Playwright title. The test plan gives the check.
- AC9: The catalogue lists the open items and the questions for David for real inconsistencies in 06 or 03. The packet changes no file in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.
- AC10: The Markdown files of the packet follow the documentation style of AGENTS.md. `CHANGELOG.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security considerations
- Auth/authz impact: none. The packet changes no code. Many cases describe access checks, so a wrong case can hide a missing check. The reviewer compares the access cases with 03.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The catalogue names synthetic fixture users only.
- Data exposure or privacy impact: none. The catalogue holds no real names, emails or data.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet is documentation only.

## Edge cases
- A parent with one Increment 2 part and later parts: only the Increment 2 part gives cases.
- A parent bullet that has no Increment 2 input, for example the AT-97 empty-values bullet with standard fields only: no case. The open items list it.
- A test on main that proves only part of a case: the evidence names the test and the missing part. If no packet plans the missing part, the case is a gap.
- Two documents place a part in different increments: the catalogue follows the later C decision. It lists the difference as an open item or a question.

## Test guidance
- AC1, AC2 -> the parent coverage check in the test plan (count the parents and their cases).
- AC3, AC4 -> the field check in the test plan (each table row has eight cells, and the state cell is "Not run").
- AC5, AC6, AC7 -> the table checks in the test plan.
- AC8 -> the evidence check in the test plan (each cited test exists on main).
- AC9 -> `git diff --stat main` shows only the packet files.
- AC10 -> the STE check, `make lint`, `make precommit` and `validate_pr.py`.

## Decision log
- 2026-12-13: The catalogue goes in `docs/acceptance/`. Reason: it is a derived acceptance artefact (DOC-01), not a requirement document and not a review record.
- 2026-12-13: The 03 access tests in scope are the 22 tests of the review record, section 6.2. The evidence adds the packets that merged later (028, 043, 044, 045, 047). Reason: 03 has no increment column, and the review record names a source for each test.
- 2026-12-13: The evidence column cites tests on main at `dfc61a1`. Reason: the review record cites `6d66c84`, and packets 028, 043, 044, 045, 046, 047 and 048 merged after it.
- 2026-12-13: The FIX-01 small profile is not on main. The Increment 2 cases use the access fixture and the demo fixture. The catalogue records this as a question for David, because 06 sections 5.13 and 5.14 name FIX-01 data.
- 2026-12-13, round 2 (Codex review of `8d9898e`): a deferred row needs a deciding source: a DEC, TEST-01 or the 06 index. Parts without one wait for a decision in section 10.1 (Q3, Q4).
- 2026-12-13, round 2: a case that a review splits keeps its ID. The new case takes the next free number, so references to earlier IDs stay valid.
- 2026-12-13, round 2: the evidence check reads the cited files at `dfc61a1`, not in the working tree.
- 2026-12-14, round 3 (Codex review of `de511dd`): 06, 03 and 07 decide each expected outcome. A test that asserts something else gives "Gap. Partial:" or "Gap. Contradicting:", never a changed outcome.
- 2026-12-14, round 3: AT-22 joins the access parents. Spec 018 delivers its local grant of Contributor in Increment 2. Q1 records that the review record, section 6.2, does not name it.
- 2026-12-14, round 3: the parts that wait for Q3 and Q4 get cases, with the evidence "Gap. Pending decision". No decision moves them, so they stay in Increment 2.
- 2026-12-14, round 3: four parallel read-only reviews checked the evidence of every cited test and walked every parent for missing parts.
- 2026-12-14, round 4 (final, PM-110 B): the fixes keep the 06 and 03 outcomes. New atomicity or evidence issues after round 4 go into the catalogue open items. The Codex review is best-effort, and the acceptance run is the real control.
