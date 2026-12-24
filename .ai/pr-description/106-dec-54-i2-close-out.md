## Summary

Spec: `docs/specs/106-dec-54-i2-close-out.md`

This packet records DEC-54 (C): the answer of David Tidey, 2026-12-24, option A of PM-303. It answers items 4 and 5 of section 8.3 of the Increment 2 acceptance record, as its section 10.5, step 1, recommends. This packet changes no code.

- DEC-54.1 defers AT-137.12 to Increment 4 under DEC-50.7 option B. The case needs risk/issue records. The deferral gives the four DEC-37.2 fields.
- DEC-54.2: the `422 link_with_detail_change` refusal of a combined text and link `PATCH` meets AT-18.4. No text change commits without the link check.

- [x] AC1: 07, section 5.33, records DEC-54 (Selected, C), decided and approved by David Tidey on 2026-12-24.
- [x] AC2: DEC-54.1 defers AT-137.12 under DEC-50.7 option B. "Deferrals (DEC-54)" gives the owner, reason, impact and replacement gate. It states that a deferral is not automatic acceptance.
- [x] AC3: DEC-54.2 states that the `422 link_with_detail_change` refusal meets AT-18.4. It names the test, packet 077 (PR #131) and spec 065 as the evidence and the reason. The text of AT-18 and AT-18.4 does not change.
- [x] AC4: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-54 and DEC-01–DEC-54. The approval paragraphs, the ledger and section 10 name DEC-54.
- [x] AC5: the acceptance record has an answer line at section 8.3, items 4 and 5, and a DEC-54 note in section 10.2. No case state changes.
- [x] AC6: no requirement, AT, DEC or OI ID of `origin/main` disappears. 07 keeps CRLF. 00-overview, 03, 06 and the catalogue do not change.

Security review disposition: no meaningful security impact. The packet changes no code. DEC-54.2 records the existing refusal and does not widen the link check.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.33: DEC-54.1 and DEC-54.2, "Deferrals (DEC-54)", "Not changed by DEC-54", findings and open items, marker changes, record fields and superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-54. Sections 1 and 5: the decision date and the approver of DEC-54.
  - Revision ledger and section 10: one row each.
- `docs/reviews/increment-2-acceptance.md`: an answer line at section 8.3, items 4 and 5. A DEC-54 note after the table of section 10.2. The case states do not change.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range assertions move to DEC-54.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/106-dec-54-i2-close-out.md` and `log/106-dec-54-i2-close-out.md`.

The deferral as recorded:

| Deferred evidence | Owner | Reason | Impact | Replacement gate |
|---|---|---|---|---|
| AT-137.12 | David Tidey | No risk/issue record exists before Increment 4 | Increment 2 does not show the FND-01 search of an `RI-` term with a risk/issue record present | The Increment 4 packet that adds risk/issue records runs AT-137.12. Increment 4 acceptance checks it |

## Tests

- `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the ID-loss script and the CRLF script.

## Items for the approver

1. 06 and the catalogue get no note. The DEC-50.10 and DEC-50.17 deferrals added none, and DEC-50.13 keeps the catalogue unchanged.
2. Impact field of DEC-54.1. The brief says "the FND-01 search of an `RI-` term is not shown in Increment 2". The `RI-` text match passes on main (partial test `test_text_and_ri_terms`). The record says that the search is not shown with a risk/issue record present.
3. The 06 AT-137 result note of 2026-12-09 says that the search part of AT-137 passes in Increment 2. DEC-54.1 now defers AT-137.12. The note stays unchanged in this packet.
4. DEC-54.2 names `title`, `description` and `team_id`. Spec 065, round 7, also refuses `project_id` with `custom_values` (AT-123). DEC-54.2 does not name that case.
5. Tests (scope exception). The brief puts test changes out of scope. Two doc tests pin the DEC-53 ranges, so they change to DEC-54, as packet 093 did. `validate_pr.py` therefore needs the test plan.

## Not in this PR (Follow-ups)

- AT-31.7, AT-136.9, the board pending indicator and AT-136.11: packet 105 and the screen reader session.
- A later run record gives the case states after DEC-54 and the other close-out work.
- The stale statements of section 9 of the acceptance record.
- 00-overview and 06: the DEC ranges stay at DEC-52.

## Checks

- `make lint`: pass.
- `make test`: pytest 5158 passed and 2 failed. Both pass when run alone:
  - `tests/test_web_config.py::test_adversarial_eslint_rule_mutation_detected[numeric-warn]` lost its `web/.eslint-mutation.config.js` file. A parallel `pytest tests/` run in the same worktree used the same file. Alone: pass.
  - `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set` measured 1.52 s under host load. Alone: pass.
- The web steps of `make test`, run after the pytest stop: Vitest 70 files, 1473 tests passed and 4 expected fail. The web build and the no-eval check pass.
- `pytest tests/` (doc tests alone): 1454 passed.
- `make changelog-check`: pass (40 fragments).
- `make security`: pass. Bandit reports no issue. `pip-audit` and both `npm audit` runs find no vulnerability.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no AT, DEC or OI ID lost in the changed documents. Only the two doc tests drop their `DEC-53` range assertions.
- CRLF script: 07 has no bare LF. `git diff origin/main` shows no change to 00-overview, 03, 06 or the catalogue.
- `make e2e-dev`: not run. The packet changes no code.
