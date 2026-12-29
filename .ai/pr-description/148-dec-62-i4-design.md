## Summary

Spec: `docs/specs/148-dec-62-i4-design.md`

This packet records DEC-62 (C), build plan item I4-00 of `docs/specs/147-increment-4-design.md`. On 2026-12-29 David Tidey answered the 17 questions of spec 147, "Decisions for David". Every answer is the recommended option A. This packet changes no code.

- DEC-62.1–DEC-62.17: one part for each decision, with the question, the answer in the option words of spec 147 and the source.
- DEC-62.18: the spec 147 design and build plan (I4-00–I4-19) are the approved Increment 4 plan. Only the 17 answers and the spec values that they adopt are C. Every other New statement of spec 147 stays P.
- Every answer is A, so no "Under B only" follow-up applies. AC-28 rule 5, the AT-106 wording, ARCHITECTURE.md 5.3, AC-24 rule 4 and ADR-0010 do not change.

- [x] AC1: 07, section 5.41, records DEC-62 (Selected, C), decided and approved by David Tidey on 2026-12-29. DEC-62.1 to DEC-62.17 give each question and the answer A in the option words of spec 147, with the spec as source. DEC-62.18 records the spec 147 design and build plan as the approved Increment 4 plan and names the parts that stay P.
- [x] AC2: 07 has the record fields, the superseded rule text, the checked facts, the "Not changed" list and the marker changes of DEC-62. It also has a ledger row and a section 10 row.
- [x] AC3: 01, 03 and 06 change the markers that DEC-62.3 and DEC-62.11 decide, with "Superseded by DEC-62.n" notes. The text of AT-19, AT-39 and AT-93 does not change.
- [x] AC4: 01, 03, ARCHITECTURE.md and ADR-0009 hold each follow-up of spec 147 that applies under answers A. They describe decided design, and no part is described as built.
- [x] AC5: every DEC range of 00, 03, 06 and 07 runs to DEC-62. The stale ranges of 00 and of the header and section 1 of 03 are fixed.
- [x] AC6: no requirement, AT, DEC or OI ID of `origin/main` disappears. Every changed line keeps CRLF.

Security review disposition: no meaningful security impact. The packet changes no code and no dependency.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.41 (new): DEC-62.1 to DEC-62.18, facts checked, "Not changed by DEC-62", findings and open items, marker changes, record fields and superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-62. Sections 1 and 5: the decision date and the approver of DEC-62.
  - Section 2, "Product and information policy": the DEC-62.11 limits are C.
  - Section 5.10: an outcome note. The P part of AT-93 is C (DEC-62.11).
  - Revision ledger and section 10: one row each.
- `docs/requirements/01-work-management.md` (CRLF):
  - PR-02 and its RAG row: C (DEC-62.11). PR-02 has no P part.
  - Section 12.1: the risk/issue title and description, progress update, action notes and list page limits are C. New C rows: the PUB-01 reason (500), the candidate page (20) and no grant limit.
  - D-04, "Browse archived work": a C (DEC-62.6) sentence gives the entry points of the archived view. The archived view sentence stays P.
  - New C sentences:
    - PR-03 counts by scope (DEC-62.7), PR-05 project history (DEC-62.12) and section 2.1 responsible person (DEC-62.10)
    - section 6.4 visibility route (DEC-62.4), CF-05 RAG exemption (DEC-62.14) and CF-11 project limit (DEC-62.9)
    - FND-01 and MY-01 switch values (DEC-62.5) and PUB-01 risk/issue corrections (DEC-62.2).
  - "How to read this document" and section 14.8: one note and one row.
- `docs/requirements/03-access-control.md` (CRLF): header and section 1 ranges (DEC-33 to DEC-62). AC-12: a C (DEC-62.4) sentence. D-02: the owner transfer sentences are C (DEC-62.3), with no automatic grant. AT-19 is C. AT-39: the ownership transfer part is C. Section 7.6: one row.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1 range. The Increment 4 row gets a C (DEC-62.18) note. Index: AT-19 and AT-93 are C, with an index note. Section 5.13: AT-93 and its two P bullets are C. Section 6.2: one row.
- `docs/requirements/00-overview.md` (CRLF): version line, purpose, 07 row and status legend ranges (DEC-47 to DEC-62). A note for DEC-48–DEC-61 and a DEC-62 paragraph. One change row.
- `docs/ARCHITECTURE.md` (CRLF):
  - 4.5, P design: the `Actor` before-state fields, `responsible_candidates()`, `task.archive` and `task.restore`, and the rules of the other Increment 4 routes.
  - 4.5, C: the `Timeouts` (DEC-62.15), the one-transaction restore (DEC-62.13) and the measurement targets (DEC-62.16).
  - 5.1: the RAG columns and checks, `project.custom_values`, `progress_update`, `progress_update_revision`, `risk_issue`, `risk_issue_revision`, the grant privileges, `activity.risk_issue_id`, `ck_activity_project`, `ix_activity_project` and the new activity actions.
  - 5.2: "Increment 4 additions": the record adapters, the CF-05 rules, the project limit set (DEC-62.9) and the viewer labels (DEC-62.17).
  - 6.1: the `project:` topic, the `project.changed` change values and `project.archive_changed` (DEC-62.8).
  - 8: the archive switch (DEC-62.5).
  - 19: one change log row.
- `docs/adr/0009-live-updates.md` (CRLF): new section "Increment 4 additions (DEC-62)", the Related row and one change history row.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings move to DEC-62 (approved scope exception).
- `docs/specs/148-dec-62-i4-design.md`, `docs/test-plans/148-dec-62-i4-design.md`, `docs/changelog/unreleased/148-dec-62-i4-design.md` and `log/148-dec-62-i4-design.md`: new. The validator counts `tests/` and `log/` as code, so it needs the spec and the test plan.

## Items for the approver

1. Build plan labels: the brief named I4-00 to I4-18. Spec 147 has I4-00 to I4-19, where I4-19 is the acceptance run. The records use the spec labels.
2. AT-39: the cell text does not change. A C (DEC-62.3) sentence marks only the ownership transfer part as C. The downgrade sentence and the historical references part stay P, because Decision 3 does not decide them. Please confirm.
3. Section 12.1: Decision 11 names the risk/issue title and description only. The task title limit and the project and task description limits stay P. The rows now hold a P part and a C part.
4. D-04, "Browse archived work": the sentence "Provide an archived view under current visibility." stays P. Decision 6 decides only the entry points, so only the entry-point sentences are C (DEC-62.6).
5. ARCHITECTURE.md 4.5: spec 147 names no action for the RAG, progress update, risk/issue and history routes. The section gives their rules and leaves the names to the build packets. The `risk_issue.*` activity actions stay in the spec words.
6. 00-overview: DEC-48 to DEC-61 have no paragraph there. The packet adds a note that points to sections 5.27 to 5.40 of 07, not 14 new paragraphs.
7. Round 2 marker check: C (DEC-62.n) sentences now hold only what option A states. Extra detail is P (spec 147, DEC-62.18), for example the restore lock order, the retryable `503`, the restore `task.changed` frame and "the project update does not change the visibility".
8. Round 3 strict marker check: 67 C segments compared with the option A words and the cited requirement text. The packet split (06), the restoration reason (01, section 12.1), the access-change mode of PUB-01 writes (ARCHITECTURE.md 4.5) and the `FOR UPDATE` hold (07, DEC-62.2) are P now.

## Not in this PR (Follow-ups)

- The header and the related-documents row of 01-work-management keep the range DEC-15–DEC-33 and DEC-01–DEC-33. The brief did not ask for them.
- The status line and the C-source statement of ARCHITECTURE.md keep DEC-15–DEC-31 and DEC-01–DEC-31.
- The Increment 4 acceptance catalogue in `docs/acceptance/` (I4-18).
- The open review comment of PR #213 on spec 147 (three non-blocking points for I4-16a, I4-03/I4-10 and I4-04/I4-10). It is for those build packets.
- OI-12 and OI-13: runtime grants of the new tables on the central instance.

## Checks

- `make lint` (round 3): passes. ruff: "All checks passed!". mypy: "no issues found in 515 source files". import-linter, tsc and ESLint pass.
- `make test` (round 3, on the amended commit): passes. pytest: "5493 passed in 1476.18s". Vitest: 81 test files and 1584 tests passed. The web build and the no-eval check pass.
- `make changelog-check`: 3 fragment files and the Unreleased section pass.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- `tests/test_architecture_names.py` first failed: the section 4.5 action list named `task.archive` and `task.restore`, which the code does not have yet. The Increment 4 action text moved to its own bullet outside the action list. The test passes.
- `make security`: not run. The brief does not ask for it, and the packet changes no dependency.
- ID-loss script against `origin/main`: no requirement, AT, DEC or OI ID lost. The two doc tests lose only their DEC-61 range strings.
- CRLF: `git -c core.whitespace=cr-at-eol diff --check` is clean. The changed CRLF files have no bare LF.
