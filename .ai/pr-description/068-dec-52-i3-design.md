## Summary

Spec: `docs/specs/068-dec-52-i3-design.md`

This packet records DEC-52 (C): the answers of David Tidey, 2026-12-20, to the 15 questions of the Increment 3 design (`docs/specs/065-increment-3-design.md`, "Decisions for David"). David chose option A for decisions 1–10 and 12–15, and option B for decision 11. DEC-52.16 approves the spec 065 design and build plan as the Increment 3 plan. It is the build plan item I3-00. It changes no code.

- [x] AC1: 07, section 5.31, records DEC-52 with 16 parts. DEC-52.1–DEC-52.15 give question, answer in option words and source. DEC-52.16 records the approved plan and the parts that stay P.
- [x] AC2: KX-06 and the CF-05 sentence change for DEC-52.11, with "Superseded by DEC-52.11" notes. CF-05 keeps "All custom fields are optional on tasks" and "required when created".
- [x] AC3: 01 records CO-01 (DEC-52.3, DEC-52.4), BK-01 (DEC-52.5, DEC-52.6), ON-02 and ON-03 (DEC-52.9) and the section 12.1 limits (DEC-52.13). The 06 Increment 4 row names bulk archive.
- [x] AC4: ADR-0008 is Accepted (DEC-52.1, 2026-12-20). "Validation result" names CF-10 as the first job. The old status text is in a superseded note.
- [x] AC5: ADR-0009 and ARCHITECTURE.md sections 3.2, 4.5, 5.1, 5.2, 5.5, 6.1, 6.6, 7.2 and 12.1 record the decided design. C only where DEC-52 decides. The rest is P (spec 065, DEC-52.16).
- [x] AC6: 07 gives DEC-15–DEC-52 and DEC-01–DEC-52. The approval paragraphs, the ledger and section 10 name DEC-52. 06, section 1, gives DEC-01–DEC-52.
- [x] AC7: no requirement, AT, DEC or OI ID disappears. The CRLF files keep CRLF. No added line holds a `PM-nnn` reference.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.31: DEC-52.1–DEC-52.16, "Not changed by DEC-52", findings and open items, marker changes, record fields and superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-52. Sections 1 and 5: the decision date and the approver of DEC-52.
  - Revision ledger and section 10: one row each.
- `docs/requirements/01-work-management.md` (CRLF):
  - CO-01: C (DEC-52.3) edit and delete rules, C (DEC-52.4) oldest first.
  - KX-06: the optional "More fields" section (DEC-52.11). CF-05: one sentence replaced (DEC-52.11).
  - BK-01: C (DEC-52.5) Increment 3 scope and C (DEC-52.6) meaning of the replacement.
  - ON-02 and ON-03: the queue, the filter and `needs_active_assignee` from P to C (DEC-52.9).
  - Section 12.1: comment limit C, and new C rows for the field label, help text, option label and filter count (DEC-52.13).
  - Change table: one row.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1 range DEC-01–DEC-52, the Increment 4 row names bulk archive (DEC-52.5), one change table row.
- `docs/adr/0008-job-queue.md` (CRLF): Status Accepted with the date. Related row. The contract-table marker paragraph: Procrastinate C with its pin. "Validation result": the status decision and CF-10 as the first job. Change history row.
- `docs/adr/0009-live-updates.md` (CRLF): the Related row names ADR-0008 as Accepted. New section "Increment 3 additions (DEC-52)": team board topic, `comments` change and the grouped `field.values_changed` event. Change history row.
- `docs/ARCHITECTURE.md` (CRLF): 3.2 Procrastinate pin. 4.5 field definition lock step (P note). 5.1 `task_comment`, `field_definition`, `field_change`, `outbox_relay_progress`, `outbox_job_effect`, `activity` and `admin_audit`. 5.2 key form, option palette, `card_field_keys` type, `field_change` state. 5.5 outbox purge cursor. 6.1 team board topic, `comments` change, grouped event. 6.6 KX-07 position store. 7.2 CF-10 job row. 12.1 `worker` row. 19 change log row.
- `docs/specs/065-increment-3-design.md`: "Answered 2026-12-20, DEC-52.11" notes in the I3-12 and I3-15 rows and the AT-56 row only.
- `tests/test_absolute_expiry_docs.py`, `tests/test_demo_public_origin_docs.py`: the range assertions move from DEC-51 to DEC-52.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/068-dec-52-i3-design.md` and `log/068-dec-52-i3-design.md`.

## Items for the approver

1. DEC-52.11 wording. The answer said "Title and responsible team stay the only required inputs". KX-06 also requires a Project or Operational choice on a team board. The text says "No custom field is a required input" and keeps that choice. Please confirm.
2. ARCHITECTURE.md 4.5. The lock order list is C (DEC-29.4). The field definition step between steps 2 and 3 is a P note after the list, not a list item. A later DEC can make it C.
3. ADR-0008 marker paragraph. It said "This ADR stays Proposed". It now marks the choice of Procrastinate C (DEC-52.1, DEC-52.2), with a superseded note. The brief named only the status and "Validation result".
4. ON-02 and ON-03. DEC-52.9 makes the queue, the filter and the `needs_active_assignee` condition C. The report and CSV sentence of ON-03 stays P.
5. Scope deviation: tests. Two doc tests pin the range DEC-51. The range DEC-52 breaks them, so their assertions change, as packet 061 did. The brief listed tests as out of scope.
6. Scope deviation: spec. `validate_pr.py` counts `log/` and the tests as code, so this packet adds `docs/specs/068-dec-52-i3-design.md`. The brief did not name a spec.
7. DEC ranges. 06, section 1, now gives DEC-01–DEC-52, because this packet changes 06. 00-overview still stops at DEC-47 and does not change. DEC-48–DEC-51 never updated either document.

## Not in this PR (Follow-ups)

- The P marker of the queue library in the 06 Increment 3 row, in JOB-01 and in ARCHITECTURE.md section 7. A later docs packet aligns them with DEC-52.1 and DEC-52.2.
- 00-overview: the DEC ranges, the purpose sentence and the DEC paragraphs stop at DEC-47.
- The CF-11 notes in 01 for the DEC-52.13 limits. Section 12.1 holds them.
- `docs/acceptance/`: the Increment 3 catalogue (I3-21).
- The build packets I3-01 to I3-23, including the Procrastinate dependency in `pyproject.toml` and `uv.lock` (I3-18).

## Checks

- `make lint`: pass.
- `make test`: pass. pytest 4235 passed, Vitest 1005 passed, web build and the no-eval check pass.
- `make changelog-check`: pass (4 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no requirement, AT, DEC or OI ID lost in the changed documents.
- CRLF script: the six CRLF files have no bare LF. The LF files stay LF.
- `git diff --name-only origin/main...HEAD`: docs, the two doc tests, the log file and the PR draft.
