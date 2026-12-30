## Summary

Spec: `docs/specs/149-i4-atomic-catalogue.md`

This docs packet adds the Increment 4 atomic acceptance catalogue (TEST-01). It is build plan row I4-18 of spec 147, approved by DEC-62.18. The catalogue holds 1085 child cases of 50 parents. Every case has the state Not run. This packet runs no test and records no result.

Behaviour change: none. The packet changes no code, no test, no requirement document, no spec of another packet, no ARCHITECTURE.md and no ADR.

Security review disposition: no meaningful security impact. The packet changes no code and no dependency.

- [x] AC1: `docs/acceptance/increment-4-catalogue.md` lists the 41 index parents that name 4, AT-137, AT-141, AT-143 and the 6 regression parents. Each maps to at least one child case and to the build packets that own its cases (section 11.1).
- [x] AC2: each of the 1085 cases has the eight fields and one expected outcome. Each has a C or P basis with its source, a setup with its fixture and the state "Not run".
- [x] AC3: the IDs continue after the highest ID in the Increment 2 and Increment 3 catalogues. AT-95.14, AT-130.12 and AT-137.12 keep their IDs. No ID has a hole.
- [x] AC4: 15 cases cite a test on main at `17d294d`, and each test exists. Each setup matches its test. 1069 cases cite a build packet label of spec 147. 1 case is manual. No test name is invented.
- [x] AC5: section 12 lists each later or packetless part with its source, AT-57 bullet 1 included. AT-141.53 to AT-141.71 (bulk archive) and AT-143.20 to AT-143.26 (owner transfer) are the new cases of "Cases with no packet in Increment 4".
- [x] AC6: AT-91.20 to AT-91.25 are the note 8 cases of DEC-61.1, each owned by I4-04. AT-91.24 is P, because only spec 147 states its outcome (Q9).
- [x] AC7: section 13 lists the manual case AT-93.32 with what David must do. Sections 14 and 15 hold 27 open items and 9 questions.
- [x] AC8: the packet changes only the catalogue and its five packet files. `validate_pr.py` passes.

## Changes

- `docs/acceptance/increment-4-catalogue.md` (new): rules, setups and the cases of sections 4 to 10. Also the coverage tables, the deferred parts, the manual case, the open items and the questions.
- `docs/specs/149-i4-atomic-catalogue.md` (new): the spec.
- `docs/test-plans/149-i4-atomic-catalogue.md` (new): the test plan with the catalogue check.
- `docs/changelog/unreleased/149-i4-atomic-catalogue.md` (new): the changelog fragment.
- `log/149-i4-atomic-catalogue.md` (new): the reasoning.
- This PR draft.

Review round 2 changes:

- Each expected outcome with two checks is now two cases. The new IDs are renumbered. AT-95.14, AT-130.12, AT-137.12 and the earlier catalogue IDs do not change.
- Seven new disclosure revision cases: grant removal and visibility change (I4-09b), update withdrawal and restore (I4-05), and risk/issue text correction, withdrawal and restore (I4-07).
- Thirteen access cases changed from C to P, because their parent text does not name the trigger. Question Q9 asks David to accept them.
- AT-92.26 and AT-92.27 state that they replace AT-92.8 and AT-92.23.
- Section 11.1 shows I4-09a for AT-88, AT-102 and AT-107. Section 11.3 counts each case once.
- The catalogue check asserts section 11.1, section 12, the note 8 cases, single outcomes, the section 11.3 sum and the question references.

Review round 3 changes:

- AT-59: 29 active and one retired project custom field allow a new field. A second case with 30 active fields expects the rejection.
- AT-70 and AT-71: each denial case names every actor and action of the parent, for both record types. The administrator cases cover each action and its audit entry.
- AT-120: the Open and Closed setups name every state of their column. The published-text row has a correct, a withdraw and a restore case.
- Thirteen cases changed from C to P, because their outcome comes only from a "New" statement of spec 147. AT-12.26 and AT-106.45 now state the C outcome.
- AT-106.37 and AT-106.38 name the team grant of their test. AT-14.5 names the administrator owner of its test. AT-121.45 names the default scope of its test.
- New cases fill the named combinations of AT-27, AT-38, AT-55, AT-57, AT-58, AT-60, AT-74, AT-76, AT-91 and AT-103.
- Section 11.2 states that AT-92.26 and AT-92.27 count twice across the catalogues.
- The catalogue check also asserts each LIF-03 pair of AT-120 and every case ID in the text.

Review round 4 changes:

- The branch is rebased on `17d294d`. The 15 cited tests are unchanged there, so the catalogue cites them at `17d294d`. Packet 150 (I4-01) cases keep their label.
- AT-19: a transfer to an administrator, and the loss of owner powers on that path.
- AT-02.6 and AT-02.7: the denied edit names the dates, the priority and the status.
- AT-120: the Open and Archived task setups of each task row also name the operational task. The check asserts it.
- AT-14: an administrator without a grant reads the grant list. A team grant removal ends the read of the member.
- AT-24: a team grant removal. AT-141: a bulk archive of operational tasks.
- The stale log lines of round 1 now say what round 3 changed. The test plan counts agree with the catalogue.

Review round 5 changes:

- AT-02: the non-owner Contributor and the responsible person are denied the PUB-01 and AC-11 writes on updates and risks/issues. The administrator without a grant succeeds. The PR-02 name, description and date order cases are here too (Q3).
- AT-12: the direct read of a withdrawn risk/issue. The owner, a non-owner Contributor and the viewer are denied the risk/issue revisions, and the owner is denied the restore.
- AT-120: every action that a LIF-03 row names has its cases, the reopening of a Closed project and the move into a project included.
- AT-56: the CF-05 exemptions for restore, grant add and removal, visibility, update withdrawal and risk/issue correction and withdrawal.
- AT-93.11 now expects "The history does not change" (C, DEC-62.11).
- AT-93.33 to AT-93.35: a rating at creation needs a reason (PR-02, PR-05).
- AT-19: a former owner who is an administrator keeps administrator authority. AT-14 and AT-38: the denied grant removal.
- AT-37: its header and section 11.1 name I4-04, whose RAG reason limit is in AT-93.8 to AT-93.11.
- Every sentence of the six files has 25 words or fewer. The check now asserts it for each case cell.

Review round 6 changes:

- Open item 7 and Q7 name all CF-05 exemption cases, AT-56.27 to AT-56.30 and AT-56.33 to AT-56.39.
- AT-120: the move into a project and the re-team of an operational task follow AC-15, AC-17 and AT-105, with their refusal cases. No move-out case names an operational task.
- AT-91.24 is P (Q9). AT-91.20 cites AC-25 rule 20. AT-12.18 states the PUB-01 outcome.
- New cases:
  - AT-14.25 to AT-14.27: the team grant and visibility revisions.
  - AT-37.32 to AT-37.34: the DEC-62.11 candidate pages and no grant limit.
  - AT-38.61 to AT-38.64: the viewer custom field values.
  - AT-121.68: the D-06 row 5 label.
- Open item 6 and Q6 say why AT-77 has no I4-15b case.

Counts:

| Kind | Count |
|---|---|
| Parents | 50 (41 index, 3 DEC, 6 regression) |
| Child cases | 1085 |
| Basis C / P | 1024 / 61 |
| Evidence: a test on main | 15 |
| Evidence: a build packet label | 1069 |
| Manual | 1 |
| Regression cases (section 10) | 45 |
| Deferred or packetless parts (section 12) | 20 rows |

Cases for each build packet (section 11.3 of the catalogue):

| Packet | Cases | Packet | Cases | Packet | Cases |
|---|---|---|---|---|---|
| I4-01 | 26 | I4-08 | 8 | I4-12c | 227 |
| I4-02 | 16 | I4-09a | 0 | I4-13 | 53 |
| I4-03 | 11 | I4-09b | 71 | I4-14 | 22 |
| I4-04 | 93 | I4-10 | 51 | I4-15a | 59 |
| I4-05 | 61 | I4-11 | 7 | I4-15b | 174 |
| I4-06 | 8 | I4-12a | 37 | I4-16a | 4 |
| I4-07 | 85 | I4-12b | 49 | I4-16b | 19 |
| I4-17 | 1 | I4-19 | 2 | Manual | 1 |

Each case counts once, so the table sums to 1085. The totals include AT-92.26 and AT-92.27, which rerun the tests of AT-92.8 and AT-92.23 (section 11.2). I4-09a owns no case, but section 11.1 names it for AT-88, AT-102 and AT-107.

## Tests

- The catalogue check of the test plan: 50 parents, 1085 cases, 0 problems. It also reports the planted errors of the adversarial cases.
- The two-clause detector found 98 hits in the round 1 catalogue and 13 now. Each of the 13 is one observation with a list of nouns, reviewed by hand.
- No application test changes. `make test` runs the repository checks.

## Items for the approver

- The case outcomes follow 06, 03 and 07. A design detail of spec 147 without a C rule gives a P case with the source "spec 147, DEC-62.18".
- AT-120 gives three cases for each denied LIF-03 pair. Each Open or Closed case names every state of its column, and it passes only in each state.
- AT-121 uses the I4-17 fixture (planned). The other cases use the access fixture with the rows of each test, as DEC-55.5 allows for Increment 3 (Q2).
- I4-19 owns the AT-92 regression cases, because no build packet names AT-92.

## Questions for David

Section 15 of the catalogue gives the facts and the options.

- Q1. Regression parents AT-01, AT-15, AT-28, AT-37, AT-45 and AT-92 have no Increment 4 index part. Recommendation: A, a DEC revises their index entries.
- Q2. DEC-55.5 covers the Increment 3 cases only. Recommendation: A, a DEC extends it to Increment 4.
- Q3. PUB-01 to PUB-03 and "correction does not refresh progress age" have no parent. Recommendation: A, AT-12 is their parent.
- Q4. AT-121 asks for Archived only in My tasks and search, but DEC-62.5 gives two values. Recommendation: A, the archived task lists are that check.
- Q5. AT-141 excludes bulk archive in its text, but spec 147 maps bulk archive to it. Recommendation: B, a DEC revises the AT-141 bullet.
- Q6. No Increment 4 route filters, sorts or groups by a custom field (AT-77). Recommendation: A, the definition requests are the whole Increment 4 part.
- Q7. The CF-05 exemptions are AT-56 cases that AT-56 does not name. Recommendation: A, a DEC accepts them.
- Q8. No C rule names the live event of a task restore. Recommendation: A, a DEC confirms the event of spec 147.
- Q9. Some cases test a trigger that the parent text does not name, or take their outcome from a "New" statement of spec 147. They are P. Recommendation: A, a DEC accepts them as C child cases.

## Not in this PR (Follow-ups)


- The build packets I4-01 to I4-17 map their tests to these case IDs in their test plans.
- The acceptance run I4-19 replaces each label with a test or a gap, and records the results.
- A DEC packet records the answers to Q1 to Q9.

## Checks

| Check | Result |
|---|---|
| Catalogue check (test plan) | 50 parents, 1085 cases, 0 problems |
| `UV_NO_SYNC=1 make lint` | Pass, in the shared environment on the branch rebased on `17d294d` |
| `UV_NO_SYNC=1 make test` | Pass, in the shared environment on the rebased branch: pytest 5578 passed, Vitest 1584 passed, build and no-eval check pass |
| `UV_NO_SYNC=1 make changelog-check` | Pass, 6 fragments |
| `.github/scripts/validate_pr.py` (fake event, base `origin/main` at `17d294d`, head `HEAD`) | "PR validation passed." |
| `git diff --name-only origin/main...HEAD` | The six packet files only |
| `make security` | Not run. The packet changes no code and no dependency |
| `make e2e-dev` | Not run. Docs only |
