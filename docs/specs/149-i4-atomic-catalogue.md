# Atomic Increment 4 catalogue (TEST-01, I4-18)

**Spec file:** `docs/specs/149-i4-atomic-catalogue.md`  
**Spec slug:** i4-atomic-catalogue  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-30

## Problem statement

- Feature acceptance (06, section 2.1, C) says: "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- DEC-62.18 (C) approves the Increment 4 plan of spec 147. Its build plan row I4-18 asks for the Increment 4 child cases from 06 and 03. It also asks for the new cases of "Cases with no packet in Increment 4".
- Main has the Increment 2 and Increment 3 catalogues only. Only build packet I4-01 (packet 150) is merged. The catalogue still cites its label, and the acceptance run maps its tests.
- Goal: one catalogue of atomic child cases for every Increment 4 parent test and test part. It also holds the coverage, deferred and manual tables, the open items and the questions for David.
- Expected outcome: the build packets I4-01 to I4-17 map their tests to the case IDs. The Increment 4 acceptance run (I4-19) runs the catalogue case by case. This packet runs nothing and records no result.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Splits the Increment 4 parents into child cases. Each case has basis, setup, action, one expected outcome, source requirements and execution state "Not run" |
| Feature acceptance (TEST-01, DEC-14) | C | 06, section 2.1 | Maps every child case to Increment 4, so that the acceptance run can count child cases |
| Increment 4 row (DEC-14, DEC-31.1, DEC-62.18) | C | 06, section 2.3 | Maps each row item to the parents that cover it |
| Acceptance test index | C | 06, section 5.2 | Takes the parents from the planned increment column |
| DEC-62.18 | C | 07-decision-register, section 5.41 | Delivers build plan row I4-18 of the approved Increment 4 plan |
| DEC-61.1, DEC-61.2 | C | 07, section 5.40 | Writes the note 8 cases under AT-91 (owner I4-04) and the note 12 regression cases under AT-92 |
| DEC-50.3, DEC-50.4, DEC-54.1, DEC-52.5, DEC-52.9, DEC-45.15, DEC-55.4, DEC-47.2, DEC-46.4, DEC-44.9 | C | 07, sections 5.23–5.34 | Lists the parts that these decisions move to or from Increment 4 |

The packet changes no requirement, no marker, no decision, no test text and no spec of another packet.

## Scope

In scope:

- `docs/acceptance/increment-4-catalogue.md`:
  - the rules, the case IDs and the setups
  - the child cases of the 41 index parents, the 3 DEC parents (AT-137, AT-141, AT-143) and the 6 regression parents
  - the coverage tables, the deferred parts and the manual cases
  - the open items and the questions for David.
- This spec, `docs/test-plans/149-i4-atomic-catalogue.md`, `.ai/pr-description/149-i4-atomic-catalogue.md`, `docs/changelog/unreleased/149-i4-atomic-catalogue.md` and `log/149-i4-atomic-catalogue.md`.

Out of scope / non-goals:

- Any edit to `docs/requirements/`, spec 147, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, code or tests.
- Running a test, or recording a result. That is I4-19.
- Test names of the build packets. A case cites its build packet label, also for I4-01 (packet 150).
- The answers to the questions for David. A later DEC packet records them.
- The Increment 2 and Increment 3 catalogues. They do not change.

## Assumptions

- The planned increment column of the 06 index is the C source of the parents (06, section 5.2, TEST-01).
- The build plan and the acceptance mapping of spec 147 (P, DEC-62.18) name the owner packet of each part.
- The catalogue cites tests on main at `17d294d`.

## How the catalogue derives the cases

### Which parents are in Increment 4

- Every row of the 06 index whose planned increment column names 4: 21 rows of 06 and 20 of 03.
- AT-137, AT-141 and AT-143: DEC-54.1, DEC-52.5 and DEC-52.9 move a part of each into Increment 4.
- AT-01, AT-15, AT-28, AT-37, AT-45 and AT-92: regression rows of the spec 147 acceptance mapping, and DEC-61.2 for AT-92. Question Q1 asks how they count.
- Total: 50 parents.

### How a parent splits into child cases

- As in the Increment 3 catalogue, section 2.2: one bullet or sentence gives one or more cases, and each case has one expected outcome.
- An outcome with two checks gives two cases, for example a refusal and the unchanged data.
- Only the Increment 4 part of a parent gives cases. A later part gives a row in the deferred table, with its source.
- A parent with earlier catalogue cases continues its IDs after the highest earlier ID. AT-95.14, AT-130.12 and AT-137.12 keep their IDs (DEC-50.3, DEC-50.4, DEC-54.1).
- AT-120 gives one case for each allowed LIF-03 pair, and three cases for each denied pair.
- A design detail of spec 147 that no C rule decides gives a P case.
- A case is C only if its parent text, or a C rule that its parent names, decides it. An access case with a trigger that its parent text does not name is P (Q9). An outcome that only a "New" statement of spec 147 gives is P too.
- A case names several actors or lifecycle states only when each gets the same outcome. Every actor, action, record type and state that a parent names is in at least one case.

### Planned evidence

- An existing test on main at `17d294d`, where the test already proves the case. The cell names the build packet that reruns it.
- Otherwise the build packet label of spec 147, I4-01 to I4-17, or I4-19 for a regression case that no build packet names.
- "Manual": what David must do.

## Questions for David

Section 15 of `docs/acceptance/increment-4-catalogue.md` gives the facts and the options. Each answer needs a DEC.

- Q1. The regression parents AT-01, AT-15, AT-28, AT-37, AT-45 and AT-92 have no Increment 4 part in the 06 index. Recommendation: A, a DEC revises their index entries.
- Q2. DEC-55.5 accepts the access fixture for the Increment 3 cases only. Recommendation: A, a DEC extends it to Increment 4. The AT-121 cases use the I4-17 fixture.
- Q3. PUB-01 to PUB-03 and the progress-age row item have no parent of their own. Recommendation: A, a DEC accepts AT-12 as their parent.
- Q4. AT-121 asks for Archived only in My tasks and search, but DEC-62.5 gives them two values. Recommendation: A, the archived task lists are the Archived only check.
- Q5. AT-141 says that bulk archive is not part of the test, but spec 147 maps bulk archive to it. Recommendation: B, a DEC revises the AT-141 bullet.
- Q6. No Increment 4 route filters, sorts or groups by a custom field, so AT-77 has no list request. Recommendation: A, the definition requests are the whole Increment 4 part.
- Q7. The CF-05 exemptions are AT-56 cases, but AT-56 does not name them. Recommendation: A, a DEC accepts them as AT-56 cases.
- Q8. No C rule names the live event of a task restore. Recommendation: A, a DEC confirms the event of spec 147, section h.
- Q9. Some cases test a trigger that the parent text does not name, or take their outcome from a "New" statement of spec 147. They are P. Recommendation: A, a DEC accepts them as C child cases.

## Acceptance criteria

- AC1: `docs/acceptance/increment-4-catalogue.md` exists. Its coverage table lists the 41 index parents whose planned increment names 4, AT-137, AT-141 and AT-143, and the 6 regression parents. Each parent maps to at least one child case and to the build packets that own its cases.
- AC2: Each child case has eight fields. They are an ID of the form `AT-nn.k`, a basis (C or P, with its source), a setup with its fixture and an action. The others are one expected outcome, source requirements, planned evidence and the execution state "Not run".
- AC3: The IDs of a parent with earlier catalogue cases continue after the highest earlier ID. AT-95.14, AT-130.12 and AT-137.12 keep their IDs. Other parents count from 1. No ID has a hole.
- AC4: The planned evidence of each case is a test on main at `17d294d`, a build packet label of spec 147 or "Manual". Each cited test exists on main. The catalogue names no test that does not exist.
- AC5: A table lists each part that a later increment covers, or that has no packet, with its source. The new cases of "Cases with no packet in Increment 4" are in the catalogue: AT-141 (bulk archive) and AT-143 (owner transfer). The parts that spec 147 assigns to Increment 5, for example AT-57 bullet 1, are deferred rows.
- AC6: The note 8 cases of DEC-61.1 (a RAG change never changes access) are child cases of AT-91, owned by I4-04.
- AC7: A manual table lists each manual case with what David must do. The catalogue lists the open items and the questions for David.
- AC8: The packet changes only its own five files and the catalogue. The Markdown follows the documentation style of AGENTS.md. `.github/scripts/validate_pr.py` passes.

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

- A parent with an Increment 2 or Increment 3 part: only the Increment 4 part gives cases, and the IDs follow the earlier IDs.
- A case that a DEC moves into Increment 4 keeps its ID (AT-95.14, AT-130.12, AT-137.12).
- A part whose feature comes in a later increment: a deferred row with the 06 index or a DEC as its source.
- A design detail of spec 147 without a C rule: a P case with the source "spec 147, DEC-62.18".
- A test on main that proves a regression case: the case cites it and names the packet that reruns it.

## Test guidance

- AC1, AC2, AC3 -> the catalogue check in the test plan (parents, eight cells, basis, state, numbering).
- AC4 -> the evidence check of the catalogue check (each cited test at `17d294d`, each label in the build plan).
- AC5, AC6, AC7 -> review of sections 9, 12, 13, 14 and 15 of the catalogue.
- AC5, AC6, AC7 -> the catalogue check for AT-91 and the manual table.
- AC8 -> `git diff --name-only origin/main...HEAD`, the style check and `validate_pr.py`.

## Decision log

- 2026-12-30: The catalogue goes in `docs/acceptance/increment-4-catalogue.md`, next to the earlier catalogues. Reason: the same derived artefact for the next increment.
- 2026-12-30: A case with no test on main cites its build packet label, not "Gap". Reason: DEC-62.18 names the owner of each part. Packet 150 (I4-01) is now on main, and its cases still cite the I4-01 label, as catalogue section 2.4 says. The acceptance run replaces each label.
- 2026-12-30: The regression rows of spec 147 get their own section and their own count. Reason: the 06 index gives these parents no Increment 4 part (Q1).
- 2026-12-30: The packet adds a test plan. The validator counts `log/` as code, as the spec 147 decision log records.
- 2026-12-30: Review round 2 splits each outcome with two checks into two cases and renumbers the new IDs. The IDs are not on main yet. The kept IDs and the earlier catalogue IDs do not change.
- 2026-12-30: Review round 3 rebuilds AT-70, AT-71 and AT-120, so that each named actor, action and state is in a case. It renumbers their new IDs.
- 2026-12-30: The branch is rebased on `17d294d`. The cited tests are unchanged there, so the catalogue cites them at `17d294d`.
