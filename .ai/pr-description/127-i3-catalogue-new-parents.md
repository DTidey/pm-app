## Summary

Spec: `docs/specs/127-i3-catalogue-new-parents.md`

This packet is the catalogue round that DEC-55.2 asks for. It derives the atomic child cases of the parent tests AT-140 to AT-145 (06, section 5.15) in `docs/acceptance/increment-3-catalogue.md`, section 8. This packet changes no code, test or requirement.

| Parent | Cases | C | P | Test on main | Gap | Manual |
|---|---|---|---|---|---|---|
| AT-140 Status-change notifications | 7 | 7 | 0 | 6 | 1 | 0 |
| AT-141 Bulk assignee replacement and team change | 11 | 11 | 0 | 5 | 6 | 0 |
| AT-142 Team retirement checklist | 18 | 18 | 0 | 15 | 3 | 0 |
| AT-143 Owner and assignee handover support | 15 | 9 | 6 | 14 | 1 | 0 |
| AT-144 KX-07 usable position on Back to board | 11 | 11 | 0 | 11 | 0 | 0 |
| AT-145 Custom fields in the task create form | 13 | 13 | 0 | 12 | 1 | 0 |
| **Total** | **75** | **69** | **6** | **63** | **12** | **0** |

The catalogue now has 57 parents and 623 child cases: 581 C, 42 P, 510 with a test on main, 5 manual and 108 gaps.

- [x] AC1: section 8 of the catalogue holds the child cases of AT-140 to AT-145. Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- [x] AC2: each case states its basis as C, with the parent bullet source (a DEC or the Increment 3 row). A case that rests on a P sentence is P, with that source. No case states a rule that its parent and the named DECs do not state. No expected outcome names an implementation detail, for example a request parameter, a key name or a link target.
- [x] AC3: each planned evidence cell names a test on main at `9a86c0d` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every gap of section 8.
- [x] AC4: the coverage tables of section 9 list the six parents. The totals are 57 parents and 623 child cases: 581 C, 42 P, 510 with a test on main, 5 manual and 108 gaps.
- [x] AC5: section 10 lists the later parts of AT-141 (bulk archive, Increment 4, DEC-52.5) and AT-143 (owner transfer, Increment 4, DEC-52.9).
- [x] AC6: section 13 has an open item for each piece of content that the parent sources do not state. This spec asks David about each one.
- [x] AC7: the packet changes no file under `docs/requirements/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. The case rows of the other 51 parents do not change.

Security review disposition: no meaningful security impact. The packet changes no code. AT-140.3 to AT-140.5 keep the rule that an assignee who cannot read the task gets no notification. No case widens access.

## Changes

- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: new title "Increment 3 items of DEC-55.2 (06, section 5.15)", with the 75 cases of AT-140 to AT-145. The old information table goes, because each of its items is now a parent.
  - Header: a revision row for packet 127. Section 2.1: the DEC-55.2 parents, 57 in total. Section 2.4: section 8 cites main at `9a86c0d`.
  - Section 9: six rows in table 9.1 and the new totals.
  - Section 10: bulk archive (AT-141) and owner transfer (AT-143) in Increment 4.
  - Section 11: twelve new gap rows.
  - Section 13: notes at open items 3 and 14. New open items 33 to 37. Section 14: an answer line at Q2 (DEC-55.2).
- `docs/specs/127-i3-catalogue-new-parents.md`, `docs/test-plans/127-i3-catalogue-new-parents.md`, this PR draft, `docs/changelog/unreleased/127-i3-catalogue-new-parents.md` and `log/127-i3-catalogue-new-parents.md`.

## Tests

No test changes. The test plan holds a catalogue check script, adapted from test plan 115. It checks the fields, the IDs, the gap and manual tables and every cited test at its commit.

## Items for the approver

Questions D1 to D5 of the spec. The catalogue records each one as an open item. No case comes from them.

- D1 (open item 33): AT-140 does not state the NT-01 omission of the actor. Recommendation: A, a DEC adds it to AT-140, and a case follows.
- D2 (open item 34): AT-141 does not state the BK-01 limit and summary. It also does not state the BK-02 atomic recheck, the non-disclosing errors, the activity events or the roles. AT-141.6 to AT-141.11 assume the administrator and the Contributor. A DEC answer to D2 can change the set. Recommendation: A, a DEC adds them, and cases follow.
- D3 (open item 35): AT-143 bullet 1 names no content beyond bullets 2 to 4. AT-143 does not limit the inactive-owner list to administrators. Recommendation: A, a DEC states that bullets 2 to 4 are the whole of bullet 1 and adds the administrator-only read.
- D4 (open item 36): a Portfolio viewer assignee or owner is inactive only by the P eligibility sentence of ON-02. AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 rest on the same sentence, so they are P. Recommendation: A, a DEC makes the sentence C, the six cases become C, and a viewer case follows.
- D5 (open item 37): AT-144 does not state the anchor card that left the board. Recommendation: A, a DEC adds it, and a case follows.

Other points for review:

- Review round 2 splits the outcomes with two or more checks. The extra checks are new cases at the end of each parent: AT-140.7, AT-142.17, AT-143.14, AT-144.8 to AT-144.11 and AT-145.11 to AT-145.13. The AT-144 numbers are those after round 5.
- Review round 3 rewords the outcomes that named an implementation detail to the parent rule. It removes AT-143.16, because AT-143.9 states the same parent outcome. It adds AT-142.18, an open task of another team that does not block the retirement (DEC-53.1 condition 1). It is a gap.
- Review round 4 grades AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 as P. They rest on the P eligibility sentence of ON-02, as D4 does. The AT-140 cases name AC-03, AC-17 and OPS-02 as sources.
- Review round 5 labels the AT-143 parent C / P. It removes two AT-144 cases about the scroll offset and the loaded count in the history state. They were a reading through DEC-52.15, not the parent text. AT-144.11 becomes AT-144.10, and AT-144.13 becomes AT-144.11.
- The test plan is deliberate. It holds the catalogue check script and the adversarial cases.
- AT-140.2 reads "current assignees" as a case for a former assignee. It is a gap.
- AT-141 has six gaps. AT-141.1 is a partial gap, because its test checks the activity entry, not the stored assignees. AT-141.3 cites the bulk-selection Playwright test, which reads the cards after the removal. The other assignees after a replacement and after a removal are gaps. Three LIF-03 role and state pairs are gaps.
- AT-142.4 (a Planned project task), AT-142.9 (a retirement after a move to Done) and AT-142.18 (an open task of another team) are gaps.
- AT-143.13 (the read-only list) and AT-145.8 (only the writable fields) are gaps.

## Not in this PR (Follow-ups)

- A test-only packet for the twelve new gaps of section 11.
- A DEC packet for the answers to D1 to D5. A later catalogue round derives any cases that the answers add.
- The update of the gaps of other parents that packets 120 to 123 closed. The catalogue still cites `db2de8c` for them.
- The Increment 3 acceptance run of the 75 new cases.

## Checks

- Catalogue check (test plan 127): 57 parents, 623 cases, basis C 581 and P 42, evidence 510, gaps 108, manual 5, 0 problems. The same check with every case at `9a86c0d`: 0 problems.
- `make lint`: pass.
- `make changelog-check`: pass, 62 fragments.
- `make test` (review round 5, on the final tree of `060e7bd`): pass. pytest 5440 passed, Vitest 1571 passed in 80 files, the web build and the no-eval check pass.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- Style: no semicolon, contraction or forbidden word in the added lines.
- No `make e2e-dev`. This is a docs packet.
