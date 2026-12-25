# Packet 115: Increment 3 atomic catalogue

## 2026-12-25: Scope and file names

- Build plan row I3-21 of spec 065. Docs only. No requirement, code or test change.
- The job prompt named `115-cf10-field-change-job` for the spec and the PR draft. That stem is a copy of packet 113. The branch and the scope name the catalogue, so the stem is `115-i3-atomic-catalogue`.
- The prompt says that a docs-only packet needs no test plan. The validator counts `log/` as code, so the packet adds one, as packet 065 did.

## 2026-12-25: Parents

- The 06 index names 3 for 50 rows. DEC-50.1 gives each 03 test its own row, so the Increment 2 derivation rule for 03 tests is no longer necessary.
- AT-31 joins as the 51st parent. DEC-47.7 places its comment journey in Increment 3, but its index entry is "2 (final in 7)". Question Q1.
- AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their Increment 2 IDs (DEC-50.3, DEC-50.4). Every other new case of a parent with Increment 2 cases continues after the highest Increment 2 ID. Reason: TEST-01 counts the cases of a parent across increments, so the IDs must not collide.

## 2026-12-25: Derivation

- Six read-only agents drafted the cases for six groups of parents, with the same brief: format, setup codes, numbering and evidence rules. Each agent verified each cited test on main at `db2de8c`.
- The integration added AT-95.27 to AT-95.30. The draft limited the team board part of AT-95 to bullets 1 to 3 and 7, after spec 065. The index places every team board part in Increment 3, so bullets 4 and 5 on a team board get cases.
- AT-86.10, the recipient limit on the new team board topic, stays. AC-27 rule 8 applies to every topic, and the team board topic is new in Increment 3.
- Deferred rows without a later part in the index cite TEST-01 and the Increment row that delivers the feature. Q1 asks David to confirm them with a DEC.
- Some Increment 3 row items have no parent test: status notification, bulk assignee replacement, retirement checklist, handover support and the KX-07 position. Section 8 lists them with their tests for information. Feature acceptance counts child cases only, so Q2 asks David how to accept them.

## 2026-12-25: Spec 065

- Seven statements called Q3 or Q4 open. Each now gives the DEC-50.3 A or DEC-50.4 A answer of 2026-12-20. The build plan row I3-21 keeps "with the answers to Q3 and Q4" as a dependency, because it names no open state.
- The AT-95 row of "Acceptance mapping" still names only the bullets 1 to 3 and 7 on a team board. The change is outside the Q3 and Q4 scope of this packet. The catalogue follows the index.

## 2026-12-25: Review fixes

- The drafts numbered their own open items. The integration renumbered section 13 but kept 7 old numbers, and 5 cells said "Refer to OPEN ITEMS". A check of all 16 references against section 13 fixed these 12.
- The 12 question references of the catalogue match section 14. The spec, the test plan, this log and the PR draft cite no open item number.
- AT-11.5 cited an AT-11 open item that section 13 did not hold. Item 32 adds it at the end, so the numbers of items 1 to 31 stay the same.
- Items 1 to 8 of section 13 carry questions Q1 to Q7. Item 3 is Q2, so the range is 1 to 8, not 1 to 6.
- The spec gets "Questions for David" with Q1 to Q7, as the brief asks. Section 14 of the catalogue keeps the facts and the options.
- The heading of section 10 had no blank line before it. No other heading of the catalogue has this fault.
