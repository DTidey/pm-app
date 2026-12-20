# Record DEC-50, the Increment 2 acceptance answers

**Spec file:** `docs/specs/061-dec-50-i2-answers.md`  
**Spec slug:** dec-50-i2-answers  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-20

## Problem statement
- `docs/reviews/increment-2-acceptance.md`, section 8, lists 15 items for the approver. No DEC answers them.
- David Tidey answered the 15 items on 2026-12-20. David accepted every recommendation of section 8. David also gave the results of the manual sessions of 2026-12-18.
- The register reserves DEC-50 for packet 061. DEC-51 (packet 066) is already in section 5.29.
- Goal: record the answers as DEC-50, with the deferrals, the manual results and the work before Increment 2 acceptance.
- Expected outcome: David and the next packets can read each answer, each deferral and the remaining work in the register.

This packet changes only documents. A spec is necessary, because `validate_pr.py` counts the packet log file `log/061-dec-50-i2-answers.md` and the two updated doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-50 | C | docs/requirements/07-decision-register.md, section 5.30 | New. Records the 15 answers in 21 parts |
| DEC-37.2 | C | 07, section 5.16 | Gives each deferral of DEC-50 its owner, reason, impact and replacement gate |
| DEC-37.10 | C | 07, section 5.16 | Moves the central-instance run to its DEC-50.17 gate. The check stays C. The old text stays in a superseded note |
| DEC-37.13, DEC-45.15 | C | 07, sections 5.16 and 5.24 | The N-017 gate excepts AT-108.33 (DEC-50.10) |
| DEC-45.8 | C | 07, section 5.24 | States the 3-second reconciliation and the 5-second closure bound (DEC-50.12) |
| DEC-47.7 | C | 07, section 5.26 | Confirmed by DEC-50.14. The record sentence excepts AT-136.8 and AT-136.29 (DEC-50.8) |
| DEC-47.13 | C | 07, section 5.26 | Confirmed by DEC-50.15. No change |
| AT-31, AT-136 | C / P | docs/requirements/06-delivery-and-acceptance.md | Records the manual results of M1 to M9. The test text does not change |
| AT-108 | C | docs/requirements/03-access-control.md | Defers AT-108.33 (DEC-50.10). The test text does not change |
| TEST-01 | C | 06, section 4 | Updates the case states of the manual cases in the review record |

The packet changes no requirement text and no marker. It adds no requirement ID.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.30, the DEC ranges, the approval paragraphs, sections 5.16, 5.24, 5.26 and 5.29, the revision ledger and section 10.
- `docs/adr/0009-live-updates.md` (CRLF): decision 12, the "Lost notifications" risk and the change history (DEC-50.12). The "Outbox lock wait" risk and validation point 10 (DEC-50.17).
- `docs/reviews/increment-2-acceptance.md`: an answer line for each item of section 8. The manual results in sections 3.3, 5, 6.1 and 7.2.
- `docs/reviews/increment-2-manual-sessions.md`: the status, the session fields, a "Results" section and the session-level fields of M6 to M9.
- `docs/reviews/live-acceptance-measurement.md`: one sentence in section 1 that points to the dated results.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the assertions that pin the old DEC ranges and the DEC-50 reservation.
- This spec, `docs/test-plans/061-dec-50-i2-answers.md`, `.ai/pr-description/061-dec-50-i2-answers.md`, `docs/changelog/unreleased/061-dec-50-i2-answers.md` and `log/061-dec-50-i2-answers.md`.

Out of scope / non-goals:
- Code. DEC-50.12 keeps `RECONCILE_SECONDS = 3.0`.
- The specs of the new packets of DEC-50.21.
- 00-overview and 06-delivery-and-acceptance. They do not name DEC-49 or DEC-51, so their DEC ranges stay.
- The 06 index entries and the 03 text of DEC-50.1, DEC-50.3, DEC-50.4 and DEC-50.5. The docs packet of DEC-50.21 applies them.
- ARCHITECTURE.md, the catalogue, the run record and section 8 of `docs/reviews/live-acceptance-measurement.md`.
- Any test run of AT-130 and any connection to `pm_app_dev`.
- The files of packet 065.

## Assumptions
- DEC-50 gets section 5.30, after section 5.29 (DEC-51). The register has no rule for an entry out of number order.
- David ran the manual sessions on `8eb6ac7`. That commit holds the acceptance commit `9f15750`.
- The manual script names `docs/reviews/live-acceptance-measurement.md`, section 8, for the results. A repository test pins that section as not run. So the results go in the script, and a later docs packet copies them (DEC-47.7).

## Proposed behavior / API

### Public interface
- No code interface changes.

### Inputs / outputs
- Inputs: the answers of David of 2026-12-20, his manual results of 2026-12-18 and the review record, section 8.
- Outputs: the documents in the scope list.
- Error handling: not applicable.

## Acceptance criteria
- AC1: 07, section 5.30, records DEC-50 (C) with 21 parts. Each part gives the question, the answer in the option words of section 8 or of the catalogue, section 14, and the source.
- AC2: DEC-50 gives the deferrals of M6 and M9, AT-108.33 and the central-instance lock wait, each with owner, reason, impact and replacement gate (DEC-37.2). The active rules in 07 and ADR-0009 that made them conditions of Increment 2 acceptance name the new gates, with superseded notes.
- AC3: DEC-50.21 lists the work before Increment 2 acceptance as descriptions, with the decision and the AT cases that each row closes. It gives no packet number. The order is a P proposal, except where DEC-50.18 and DEC-50.19 fix it.
- AC4: DEC-45.8 and ADR-0009 state the 3-second reconciliation and the 5-second closure bound. Each replaced sentence stays in a "Superseded by DEC-50.12" note.
- AC5: every "DEC-50 is reserved for packet 061." sentence of 07 is replaced. The C sentences keep the old text in "Superseded by DEC-50" notes.
- AC6: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-51 and DEC-01–DEC-51. The approval paragraphs, the ledger and section 10 name DEC-50.
- AC7: `docs/reviews/increment-2-acceptance.md`, section 8, has one "Answer (2026-12-20, DEC-50.n)" line for each item.
- AC8: the manual results are in `docs/reviews/increment-2-manual-sessions.md`. The case states change only as the results allow.
- AC9: no requirement, AT, DEC or OI ID of `origin/main` disappears. The changed lines of the CRLF files use CRLF.

## Security considerations
- Auth/authz impact: none. The packet changes documents only.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The record names no host, password or token.
- Data exposure or privacy impact: none. The manual results name no participant.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: DEC-50.12 keeps the 5-second closure bound of a lost `session_ended`. DEC-50.17 defers an evidence run, not a control.

## Edge cases
- DEC-50 follows DEC-51 in the register. The section number follows the order of entry.
- Item 1 holds six questions. Each question gets its own part.
- M5 passes, but its 403 rows have no verdict. DEC-50.20 plans the work for them.

## Test guidance
- AC1 to AC6 -> `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, ID-loss and CRLF checks.
- AC7, AC8 -> manual read of the two review files.
- AC9 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-20: DEC-50 gets section 5.30, because section 5.29 holds DEC-51 and the register has no rule for out-of-order entries.
- 2026-12-20: the two doc tests change, because the brief requires the ranges DEC-01–DEC-51 and those tests pinned the older ranges.
