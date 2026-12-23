## Summary

Spec: `docs/specs/093-dec-53-retirement.md`

This packet records DEC-53 (C): the answer of David Tidey, 2026-12-22, to the packet 087 review finding PM-274. A task of a Completed, Cancelled or archived project does not block the retirement of its team. It keeps the retired team as history. LIF-03 still refuses its team change. Packet 089 built the behaviour (PR #153). This packet changes no code.

- [x] AC1: 07, section 5.32, records DEC-53 (Selected, C), decided and approved by David Tidey on 2026-12-22. DEC-53.1 gives the question, the answer, the four conditions of the code and the source.
- [x] AC2: 07 gives DEC-15–DEC-53 and DEC-01–DEC-53. The approval paragraphs, the ledger and section 10 name DEC-53.
- [x] AC3: 01, section 5.1, states the tasks that block retirement (C, DEC-53.1). BK-02 says that the checklist lists only these tasks. The old text is in "Superseded by DEC-53.1" notes.
- [x] AC4: the DEC-41.1 row of 07 gets the C (DEC-53.1) exception. The DEC-43 row and the DEC-43 sentence of 01 name the other unarchived tasks of a retired team.
- [x] AC5: spec 065 gets one decision log line that points to DEC-53.1 for the section e checklist. No other spec 065 text changes.
- [x] AC6: no requirement, AT, DEC or OI ID disappears. The CRLF files keep CRLF. 00-overview does not change.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.32: DEC-53.1, "Not changed by DEC-53", findings and open items, marker changes, record fields and superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-53. Sections 1 and 5: the decision date and the approver of DEC-53.
  - Section 5.20: the DEC-41.1 row gets a C (DEC-53.1) exception.
  - Section 5.22: the DEC-43 row names the other unarchived tasks of a retired team, with a superseded note.
  - Revision ledger and section 10: one row each.
- `docs/requirements/01-work-management.md` (CRLF):
  - Section 5.1, the team retirement integrity rule: the precondition names the tasks that block retirement. The DEC-43 sentence changes. Both keep the old text in "Superseded by DEC-53.1" notes.
  - BK-02: a new C (DEC-53.1) sentence on the retirement checklist.
  - Change table: one row.
- `docs/specs/065-increment-3-design.md`: one decision log line.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range assertions move to DEC-53.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/093-dec-53-retirement.md` and `log/093-dec-53-retirement.md`.

DEC-53.1 as recorded: a task blocks the retirement of its team when all four conditions are true. Its responsible team is the team. It is not archived. Its state is not Done. It has no project, or its project is not archived and is Planned, Active or On Hold.

## Items for the approver

1. Cancelled projects. The brief says "a Completed or archived project". The code (`blocks_retirement()`, `OPEN_LIFECYCLE`) and spec 089 also leave out a Cancelled project. DEC-53.1 states the rule as the code does.
2. Tests (scope exception). The brief puts test changes out of scope. Two doc tests pin the DEC-52 ranges and fail when the ranges move. They change to DEC-53, as packet 068 did for DEC-52.
3. DEC-43. Its reason sentence "A retired team has no outstanding tasks, so Done is the only column ..." is no longer true. The sentence changes in 01 and in the 07 row, with superseded notes. The DEC-43 rule does not change.
4. DEC-41.1 row. It gets an added C (DEC-53.1) exception. Its 2026-12-07 answer text stays.
5. 00-overview does not change. The glossary term "Outstanding task" keeps its text. The DEC-41.1 summary in 00-overview still gives the 2026-12-07 rule without the exception.
6. Scope deviation: spec and test plan. `validate_pr.py` counts `log/` and the tests as code, so this packet adds them. The brief did not name them.

## Not in this PR (Follow-ups)

- Spec 065, section a: "It shows Done tasks only, because the team has no outstanding work (DEC-41.1, DEC-43)." After DEC-53.1, a retired team board can also hold tasks of a Closed or archived project. Section e still describes the checklist list as "not Done and not archived". The decision log line points to DEC-53.1. The brief allowed no other change.
- 00-overview: the DEC ranges, the DEC paragraphs and the DEC-41.1 summary.
- 06-delivery-and-acceptance: the DEC range stays at DEC-52.

## Checks

- `make lint`: pass.
- `make test`: exit 0. pytest 4912 passed. Vitest 60 files, 1333 tests passed and 4 expected fail. The web build and the no-eval check pass.
- `pytest tests/` (doc tests alone): 1421 passed.
- `make changelog-check`: pass (29 fragments).
- `make security`: pass. Bandit reports no issue. `pip-audit` and both `npm audit` runs find no vulnerability.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no requirement, AT, DEC or OI ID lost in the changed documents. Only the two doc tests drop their `DEC-52` range assertions.
- CRLF script: 01 and 07 have no bare LF. `git diff origin/main` shows no change to 00-overview or 06.
