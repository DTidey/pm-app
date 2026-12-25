# Atomic Increment 3 catalogue (TEST-01, I3-21)

**Spec file:** `docs/specs/115-i3-atomic-catalogue.md`  
**Spec slug:** i3-atomic-catalogue  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement

- Feature acceptance (06, section 2.1, C) says: "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- Spec 065, build plan row I3-21, approved by DEC-52.16, asks for the Increment 3 child cases from 06 and 03. David approved the start of this packet.
- Main has the Increment 2 catalogue only. Every Increment 3 build packet (I3-01 to I3-20 and I3-22) is merged, so their tests are on main.
- Spec 065 still says in several places that the catalogue questions Q3 and Q4 are open. DEC-50.3 A and DEC-50.4 A answered them on 2026-12-20.
- Goal: one catalogue of atomic child cases for every Increment 3 parent test and test part, with the coverage, deferred, gap and manual tables.
- Expected outcome: the Increment 3 acceptance run (I3-23) can run the catalogue case by case and record one result for each case. This packet runs nothing and records no result.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 4 | Splits the Increment 3 parents into child cases. Each case has basis, setup, action, one expected outcome, source requirements and execution state "Not run" |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Maps every child case to Increment 3, so that the acceptance run can count child cases |
| Increment 3 row (DEC-14, DEC-31.1) | C | 06, section 2.3 | Lists the row items that no parent test names (section 8 of the catalogue) |
| Acceptance test index | C | 06, section 5.2 | Takes the parents from the planned increment column, with the 03 rows of DEC-50.1 |
| DOC-01 (atomic cases derive from 06) | C | 06, section 4 | The catalogue derives from 06 and 03. It holds no new rule |
| DEC-50.1, DEC-50.3, DEC-50.4 | C | docs/requirements/07-decision-register.md, section 5.30 | Uses the index rows of the 03 tests. Keeps AT-95.12, AT-95.13, AT-130.11 and AT-130.13 as Increment 3 cases. Defers AT-95.14 and AT-130.12 to Increment 4 |
| DEC-52.16 | C | 07, section 5.31 | Delivers build plan row I3-21 of the approved Increment 3 plan |
| DEC-47.2, DEC-47.4, DEC-47.5, DEC-47.7, DEC-47.11, DEC-45.15, DEC-45 build-plan conditions 3 and 4, DEC-52.5, DEC-54.2 | C | 07, sections 5.24, 5.26, 5.31 and 5.33 | The catalogue lists the parts that these decisions move to or from Increment 3 |

The packet changes no requirement, no marker, no decision and no test text. It corrects only the Q3 and Q4 statements of spec 065.

## Scope

In scope:

- `docs/acceptance/increment-3-catalogue.md`, the catalogue:
  - the rules, the case IDs and the setups
  - the child cases of the 51 Increment 3 parents
  - the items of the Increment 3 row without a parent test
  - the coverage tables, the deferred parts, the gaps and the manual cases
  - the open items and the questions for David.
- `docs/specs/065-increment-3-design.md`: the statements that call Q3 and Q4 open now give the answers DEC-50.3 A and DEC-50.4 A, with a dated decision log line.
- This spec, `docs/test-plans/115-i3-atomic-catalogue.md`, `.ai/pr-description/115-i3-atomic-catalogue.md`, `docs/changelog/unreleased/115-i3-atomic-catalogue.md` and `log/115-i3-atomic-catalogue.md`.

Out of scope / non-goals:

- Any edit to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, code or tests.
- Running a test, or recording a result. That is I3-23.
- New tests. A case with no test on main is a gap. This packet does not invent a test for it.
- The answers to the questions for David. A later DEC packet records them.
- The Increment 2 catalogue. It does not change (DEC-50.13).

## Assumptions

- The planned increment column of the 06 index is the C source of the parents (06, section 5.2, TEST-01).
- Some parts have no later increment in the index, but a later Increment row delivers their feature. Such a part maps to that row by TEST-01. Question Q1 of the catalogue asks David to confirm this.
- The catalogue cites tests on main at `db2de8c`.

## How the catalogue derives the cases

### Which parents are in Increment 3

- Every row of the 06 index whose planned increment column names 3. DEC-50.1 gives each 03 test its own row, so the 03 tests need no derivation rule. There are 50 rows.
- AT-31: DEC-47.7 places its comment journey in Increment 3, but its index entry does not name 3. The catalogue adds it and asks Q1.
- Total: 51 parents, 25 of 06 and 26 of 03.

### How a parent splits into child cases

- As in the Increment 2 catalogue, section 2.2: one bullet or sentence gives one or more cases, and each case has one expected outcome.
- Only the Increment 3 part of a parent gives cases. A later part gives a row in the deferred table, with its source.
- A parent with Increment 2 cases continues its IDs after the highest Increment 2 ID. AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their IDs (DEC-50.3, DEC-50.4).

### Planned evidence

- An existing test on main at `db2de8c`: `file::test` for pytest, or the file and the test title in quotes for Vitest and Playwright.
- "Manual": what David must do. The catalogue lists each manual case.
- "Gap": no test on main proves the case. "Gap. Partial:" and "Gap. Contradicting:" name a test that proves less or asserts another result.
- Every build packet is merged, so no case waits for an unmerged packet.

## Questions for David

The catalogue found these inconsistencies or open rules in 06, 03 and 07. Section 14 of `docs/acceptance/increment-3-catalogue.md` gives the facts and the options. Each answer needs a DEC.

- Q1. Index entries do not name a later or an earlier part. AT-31 has a comment journey in Increment 3 (DEC-47.7). AT-57–AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123 have parts in later increments. Recommendation: A, a DEC revises these index entries.
- Q2. The status notification, bulk assignee replacement, retirement checklist, handover support and KX-07 position have no parent test. Recommendation: A, a DEC adds parent tests for them.
- Q3. The AT-106 owner transfer in the bulk team change has no test and no deferral. Recommendation: A, a test-only packet adds the owner transfer with SQL, as the Increment 2 tests did.
- Q4. AT-107 names a grant removal, which comes in Increment 4. The tests use a membership removal. Recommendation: A, a DEC states that the membership removal is the Increment 3 trigger.
- Q5. 06 names FIX-01 data, but most cited tests write their own rows on the access fixture. Recommendation: A, a DEC accepts this for the Increment 3 cases.
- Q6. No measurement on main samples the AT-130 team board and two-board changes. Recommendation: A, a measurement packet adds them, and the acceptance run measures AT-130.1 again.
- Q7. The AT-84 comment case expects a visible change on a board, but a card shows no comment. Recommendation: A, a DEC states that the column invalidation and the refetch are the board outcome.

## Acceptance criteria

- AC1: `docs/acceptance/increment-3-catalogue.md` exists. Its coverage tables list the 50 parents of the 06 index whose planned increment names 3, and AT-31 for its comment journey (DEC-47.7). Each parent maps to at least one child case.
- AC2: Each child case has eight fields. They are an ID of the form `AT-nn.k`, basis (C or P, with its source), setup and action. The others are one expected outcome, source requirements, planned evidence and the execution state "Not run".
- AC3: The IDs of a parent with Increment 2 catalogue cases continue after the highest Increment 2 ID. AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their IDs. Other parents count from 1 with no hole.
- AC4: A deferred-parts table lists each parent part that is in a later increment. Each row names the later increment and its source: the 06 index, a DEC or TEST-01.
- AC5: A gap table lists every child case whose planned evidence is "Gap". A manual table lists every manual case with what David must do. The catalogue invents no test.
- AC6: Each test that the catalogue cites as evidence exists on main at `db2de8c`: each pytest `file::test`, each Vitest title and each Playwright title. The test plan gives the check.
- AC7: The catalogue lists the Increment 3 row items without a parent test, the open items and the questions for David.
- AC8: Spec 065 no longer says that Q3 or Q4 is open or unanswered. Each corrected statement gives DEC-50.3 A or DEC-50.4 A. A dated decision log line records the change.
- AC9: The packet changes no file in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`. The Markdown follows the documentation style of AGENTS.md. `.github/scripts/validate_pr.py` passes.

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

- A parent with an Increment 2 part and an Increment 3 part: only the Increment 3 part gives cases. Their IDs follow the Increment 2 IDs.
- A case that a DEC moves between increments keeps its ID (AT-95.12, AT-95.13, AT-130.11, AT-130.13).
- The index shows a part as Increment 3, but its feature comes later: a deferred row with TEST-01 as its source, and question Q1.
- A test on main that proves only part of a case: the evidence names the test and the missing part. The case is a gap.
- A test that asserts another outcome than 03 or 06: "Gap. Contradicting:". The outcome follows 03 or 06.

## Test guidance

- AC1, AC2, AC3 -> the catalogue check in the test plan (parents, eight cells, basis, state, numbering).
- AC4, AC5 -> the table checks of the catalogue check (deferred sources, gap and manual tables against the case rows).
- AC6 -> the evidence check of the catalogue check (each cited test at `db2de8c`).
- AC7 -> review of sections 8, 13 and 14 of the catalogue.
- AC8 -> `grep -n "Q3\|Q4" docs/specs/065-increment-3-design.md`.
- AC9 -> `git diff --name-only origin/main...HEAD`, the style check and `validate_pr.py`.

## Decision log

- 2026-12-25: The catalogue goes in `docs/acceptance/increment-3-catalogue.md`, next to the Increment 2 catalogue. Reason: the same derived artefact for the next increment.
- 2026-12-25: The case IDs continue after the Increment 2 IDs of a parent. Reason: TEST-01 counts every child case of a parent across increments, so the IDs must not collide.
- 2026-12-25: The packet file stem is `115-i3-atomic-catalogue`, after the branch name and the scope of the job. The job prompt named `115-cf10-field-change-job` for the spec and the PR draft. That name belongs to packet 113 and does not describe this packet.
- 2026-12-25: The packet adds a test plan. The validator counts `log/` as code, as the spec 065 decision log records.
- 2026-12-25: Six parallel read-only drafts derived the cases for groups of parents. The integration added the team board cases of AT-95 bullets 4 and 5. The index places every team board part of AT-95 in Increment 3.
