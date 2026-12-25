## Summary

Spec: `docs/specs/124-dec-55-i3-catalogue-answers.md`

This packet records DEC-55 (C), the answers of David Tidey of 2026-12-25. He chose option A for the Increment 3 catalogue questions Q1 to Q7. He accepted the CF-10 edit wait (item N1). This packet applies the follow-up changes in 06, 04 and the register. This packet changes no code.

- DEC-55.1: ten 06 index entries name their later parts, as catalogue section 10 derives them.
- DEC-55.2: new parent tests AT-140 to AT-145 in 06, section 5.15.
- DEC-55.3: packet 120 adds the AT-106 owner transfer scenario with SQL.
- DEC-55.4: the team membership removal is the Increment 3 trigger of AT-107. The grant removal stays in Increment 4.
- DEC-55.5: the access fixture with the rows of each test is accepted for the Increment 3 cases.
- DEC-55.6: a later measurement packet, with no number yet, adds the team board and two-board samples to the AT-130 tool.
- DEC-55.7: the column invalidation and the refetch are the board outcome of the AT-84 comment case. Packet 122 tests AT-84.14.
- DEC-55.8: the CF-10 edit wait on large fields is an accepted deviation from the write response target of 04, section 5.

- [x] AC1: 07, section 5.34, records DEC-55 (Selected, C), decided and approved by David Tidey on 2026-12-25. It has eight parts, DEC-55.1 to DEC-55.8, one for each answer, in the register format of DEC-54.
- [x] AC2: the ten 06 index entries of Q1 name the later parts of catalogue section 10. They are AT-31, AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123. An "Index revised" note keeps the old entries in a "Superseded by DEC-55.1" note.
- [x] AC3: 06, section 5.15, holds the parent tests AT-140 to AT-145. Each bullet cites the Increment 3 row or a named DEC. The index, TEST-01 and the Increment 3 row name them. DEC-55 lists the content that the sources do not state.
- [x] AC4: the R-014 row of DEC-45.15 names the team membership removal as the Increment 3 trigger of AT-107. It keeps the old text in a "Superseded by DEC-55.4" note.
- [x] AC5: 04, section 5, has a C (DEC-55.8) note that records the CF-10 deviation, with the field size, the 5.7-second wait and the task page state. DEC-55.8 gives the numbers of test plans 112 and 114.
- [x] AC6: the acceptance record has an answer line at Q1 to Q7 and at item N1. No case state changes.
- [x] AC7: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-55 and DEC-01–DEC-55. The approval paragraphs, the section 5 introduction, the ledger and section 10 name DEC-55.
- [x] AC8: no requirement, AT, DEC or OI ID of `origin/main` disappears. 04, 06 and 07 keep CRLF. 00-overview, 03 and the catalogue do not change.

Security review disposition: no meaningful security impact. The packet changes no code. No new parent text widens access. DEC-55.8 applies to CF-10 jobs only.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.34: DEC-55.1 to DEC-55.8, "Content that the sources do not state" and "Not changed by DEC-55". Also findings and open items, marker changes, record fields and superseded rule text.
  - Section 5.24: the R-014 row of DEC-45.15 names the Increment 3 trigger of AT-107 (DEC-55.4).
  - Version line, section 1 and section 5 heading: ranges to DEC-55. Sections 1 and 5: the decision date and the approver of DEC-55.
  - Revision ledger and section 10: one row each.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF):
  - Section 5.2: ten revised index entries (DEC-55.1), six new rows and two "Index revised" notes.
  - Section 5.15 (new): AT-140 to AT-145 (DEC-55.2).
  - Section 4: TEST-01 names AT-140 to AT-145 as parent aliases. Section 2.3: the Increment 3 row names them.
  - Section 1: the ranges run to DEC-55 and AT-145. Section 6.2: one row.
- `docs/requirements/04-non-functional-and-operations.md` (CRLF): a C (DEC-55.8) note after the table of section 5, and a row in "Requirements revised or added".
- `docs/reviews/increment-3-acceptance.md`: an answer line at Q1 to Q7 (section 9.1), at item N1 (section 9.2) and in section 6.3. The case states do not change.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings and their comments move to DEC-55.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/124-dec-55-i3-catalogue-answers.md` and `log/124-dec-55-i3-catalogue-answers.md`.

New parent tests and their sources:

| Test | Subject | Sources |
|---|---|---|
| AT-140 | Status-change notifications | DEC-42.3. Increment 3 row: "comment/status notification completion", "Selected notifications respect current access" |
| AT-141 | Bulk assignee replacement and team change | DEC-52.5, DEC-52.6, DEC-53.1 |
| AT-142 | Team retirement checklist | DEC-41.1, DEC-53.1 |
| AT-143 | Owner and assignee handover support | DEC-52.9. Increment 3 row: "Inactive ownership/assignment ... cases pass" |
| AT-144 | KX-07 usable position on Back to board | DEC-47.17, DEC-52.15 |
| AT-145 | Custom fields in the task create form | DEC-52.11 |

## Tests

- `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the ID-loss script and the CRLF script.

## Items for the approver

1. Content that the Q2 sources do not state. The parents do not restate it. Decide whether the later catalogue round derives child cases from these C rules:
   - AT-140: the omission of the actor (NT-01).
   - AT-141: the BK-01 limit of 100 selected IDs and the summary before confirmation. The BK-02 recheck in one atomic transaction, the non-disclosing errors and one activity event for each changed task. The roles that can run a bulk action.
   - AT-143: the `needs_active_assignee` condition. DEC-52.9 names the flag only. AT-143 refers to ON-03 for the condition.
   - AT-144: an anchor card that left the board. A test on main covers it, but DEC-47.17 and DEC-52.15 do not state it.
2. Still open, not answered by DEC-55:
   - Item N4: Increment 2 acceptance.
   - Item 9: are the AT-106.16 and AT-106.20 answers a denial in the sense of 03?
   - Item 11: does the discussion route meet the administrator part of AT-29?
   - Item 15: does the sample of 8 type pairs prove "every other type change" (AT-58)?
   - Item 21: AT-80 and AT-81, "deactivated" read as suspended.
   - Item 24: AT-97 and CF-15, a suspended person in the person sort.
   - Item 25: AT-61, the `422` and the notice for filters that 06 says "must not offer".
   - Item 32: AT-11, which project total 06 means.
3. DEC-55.8 uses "inactive (`aria-disabled`)" for the Set and Save controls. The draft of packet 117 said "disables its edit control". Spec 117 uses `aria-disabled`, not `disabled`.
4. 06 section 1 now gives the range DEC-01–DEC-55. 00-overview keeps its old range.
5. Tests (scope exception): the two doc tests change their range strings and the comments next to them. Nothing else in them changes.

## Not in this PR (Follow-ups)

- The later catalogue round that derives the child cases of AT-140 to AT-145.
- Packet 120 (AT-106.21 to AT-106.24) and packet 122 (AT-84.14).
- The AT-130 measurement packet of DEC-55.6, and the new AT-130.1 measurement.
- A later run record with the case states after DEC-55.
- 00-overview: the DEC range.

## Checks

- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make test`: pass. pytest 5364 passed. Vitest 78 files, 1552 tests passed. The web build and the no-eval check pass. The changelog check passes.
- `make changelog-check`: pass (56 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no AT, DEC or OI ID lost in 04, 06, 07 or the acceptance record.
- CRLF script: 04, 06 and 07 have no bare LF. `git diff origin/main` shows no change to 00-overview, 03 or the catalogue.
- `make security`: not run. The packet changes no code and no dependency.
- `make e2e-dev`: not run. The packet changes no code.
