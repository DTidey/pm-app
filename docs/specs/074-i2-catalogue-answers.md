# Apply the Increment 2 catalogue answers

**Spec file:** `docs/specs/074-i2-catalogue-answers.md`  
**Spec slug:** i2-catalogue-answers  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-21

## Problem statement
- DEC-50 (C) answers the six questions of the Increment 2 catalogue, section 14. DEC-50.21, row 1, asks a docs packet to apply four of the answers.
- DEC-50.1: the 06 index shows "—" as the planned increment of every 03-access-control test. The index needs the planned increment of each 03 test.
- DEC-50.3: the AT-130 index entry must place the team board, two-board and project page samples in Increments 3 and 4.
- DEC-50.4: the AT-95 index entry must place the comment and team-change parts in Increment 3 and the restore part in Increment 4.
- DEC-50.5: the P sentence of AT-111 must ask for the audit of the suspension only.
- Goal: apply these four answers in 06-delivery-and-acceptance and 03-access-control. Decide nothing new.
- Expected outcome: AT-130.11–AT-130.13, AT-95.12–AT-95.14 and AT-111.8 leave the Increment 2 cases.

This packet changes only documents. A spec is necessary, because `validate_pr.py` counts the packet log file as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 5.2 | The index shows the planned increment of each 03 test (DEC-50.1) |
| AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-70–AT-92, AT-100–AT-111 | C, C / P or P (unchanged) | 06, section 5.2 | Planned increment added. The AT-70–AT-90 and AT-100–AT-111 group rows split into one row for each test |
| AT-130 | C | 06, section 5.2 | Index entry revised (DEC-50.3). Test text unchanged |
| AT-95 | C | 06, section 5.2 | Index entry revised (DEC-50.4). Test text unchanged |
| AT-111 | C / P | docs/requirements/03-access-control.md, section 5.5 | The P audit sentence names the suspension only (DEC-50.5). The sentence stays P |

The packet adds no requirement ID and removes none. No marker changes.

## Scope
In scope:
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): the section 5.2 index and three "Index revised" notes. Also one C note on the cases that leave Increment 2, and one row of the section 6.2 change table.
- `docs/requirements/03-access-control.md` (CRLF): the AT-111 P sentence and one row of the section 7.6 change table.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- 07-decision-register. The DEC-50.21 table has no column or pattern for a done row, so it does not change.
- DEC-50.21 rows 2 to 7: tests, harness, code and the AT-130 run.
- The text of the acceptance tests, except the AT-111 P sentence (DEC-50.5).
- The Increment rows of 06, section 2.3. DEC-50.3 and DEC-50.4 name the index entries only.
- `docs/acceptance/increment-2-catalogue.md` and `docs/reviews/` (DEC-50.13).
- Spec 065, 00-overview, code, tests, dependencies and migrations.

## Assumptions
- DEC-50.1 decides that each 03 test has an index entry. It does not list the values. The values apply the TEST-01 rule (C) with the sources in the "Edge cases" section.
- Each entry gives the first planned increment. It names each later part with its increment.
- Source: 06, section 2.1, "The index in section 5.2 shows the increment for each part."
- The 23 access parents of the catalogue, section 9.2, keep their Increment 2 parts. So the Increment 2 case set changes only as DEC-50 states.
- The revision date is the DEC-50 decision date, 2026-12-20, as for the DEC-47 index notes.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: DEC-50, the catalogue, the review and run records, the Increment rows of 06 and spec 065.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
- AT-88: "—" becomes "2 (grant removal in 4)".
- AT-130, old entry: "2 (export running in 6, final in 7)".
- AT-130, new entry: "2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7)".

## Acceptance criteria
- AC1: the 06 index gives a planned increment for each 03 test: AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-70–AT-92 and AT-100–AT-111. No 03 row shows "—". An "Index revised (DEC-50.1)" note names the sources and keeps the old rows in a "Superseded by DEC-50.1" note.
- AC2: each of the 23 access parents of the catalogue, section 9.2, keeps its Increment 2 part. The entry shows it as the first increment or as a part "in 2". An Increment 1 part from the test plans of packets 007, 008 and 009 shows as the first increment. The later parts match the catalogue, section 10.
- AC3: the AT-130 entry shows the team board and two-board samples in Increment 3 and the project page sample in Increment 4 (DEC-50.3). The AT-95 entry shows the comment and team-change parts in Increment 3 and the restore part in Increment 4 (DEC-50.4). Each keeps its old entry in a superseded note.
- AC4: a C (DEC-50.3, DEC-50.4) note says that AT-130.11–AT-130.13 and AT-95.12–AT-95.14 are not Increment 2 cases.
- AC5: the AT-111 P sentence names the suspension only, with a "Superseded by DEC-50.5" note. The sentence stays P.
- AC6: the change tables of 06 (section 6.2) and 03 (section 7.6) each have one new DEC-50 row. 07 does not change.
- AC7: no requirement, AT, DEC or OI ID of `origin/main` disappears. The changed lines of the CRLF files use CRLF. No added line holds a `PM-nnn` reference.

## Security considerations
- Auth/authz impact: none. The packet changes no code and no access rule. It changes when access tests are planned to pass.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that no access test of the catalogue, section 9.2, leaves Increment 2, other than the cases that DEC-50 names.

## Edge cases
- Sources of the values (AC1). The catalogue, sections 9.2 and 10, gives the 23 access parents with an Increment 2 part and their later parts. Spec 065 (DEC-52.16) gives the Increment 3 parts.
- The test plans of packets 007, 008 and 009 give the Increment 1 parts. Examples are the first admission of AT-22, the bootstrap of AT-110 and the viewer team reads of AT-109.
- The Increment rows of 06, section 2.3, give AT-91 (Increment 4) and AT-92 (Increment 2). The 03 test text names the later parts of AT-91 and AT-103.
- DEC-37.12 and DEC-45.15 give the gates of AT-78, AT-101, AT-103 and AT-104. DEC-46.4 and DEC-52.5 place the archive writes of AT-78 in Increment 4.
- AT-19 rests on the TEST-01 rule and the Increment 4 row alone. The PR draft lists it for the approver.
- The new rows of AT-70–AT-90 and AT-100–AT-111 need a subject. Where the catalogue has a heading, the subject uses it. The other subjects are short descriptions of the 03 test text.

## Test guidance
- AC1, AC2, AC3 -> the index script of the test plan, and a manual read of section 5.2.
- AC4, AC5, AC6 -> grep checks and a manual read.
- AC7 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-21: the group rows split into one row for each test, so each test has its own entry.
- 2026-12-21: 07 does not change. The DEC-50.21 table has no pattern for a done row.
- 2026-12-21: where the sources give a later part, the entry shows it, as the other 06 entries do.
- 2026-12-21, round 2: the entries also show the Increment 1 parts of the packet 007, 008 and 009 test plans. They also show the later parts that the 03 test text names.
