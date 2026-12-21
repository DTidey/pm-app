## Summary

Spec: `docs/specs/074-i2-catalogue-answers.md`

This packet applies DEC-50.21, row 1: the catalogue answers DEC-50.1, DEC-50.3, DEC-50.4 and DEC-50.5 in 06-delivery-and-acceptance and 03-access-control. It decides nothing new. It changes no code. After it, AT-130.11–AT-130.13, AT-95.12–AT-95.14 and AT-111.8 are not Increment 2 cases.

- [x] AC1: the 06 index gives a planned increment for each 03 test (50 tests). No 03 row shows "—". The "Index revised (DEC-50.1)" note names the sources and keeps the old rows.
- [x] AC2: the 23 access parents of the catalogue, section 9.2, show 2 as their first increment. Their later parts match the catalogue, section 10.
- [x] AC3: AT-130 shows the team board and two-board samples in 3 and the project page sample in 4 (DEC-50.3). AT-95 shows the comment and team-change parts in 3 and the restore part in 4 (DEC-50.4). Each keeps its old entry in a superseded note.
- [x] AC4: a C (DEC-50.3, DEC-50.4) note says that AT-130.11–AT-130.13 and AT-95.12–AT-95.14 are not Increment 2 cases.
- [x] AC5: the AT-111 P sentence names the suspension only, with a "Superseded by DEC-50.5" note. The sentence stays P.
- [x] AC6: the change tables of 06 (section 6.2) and 03 (section 7.6) each get one DEC-50 row. 07 does not change.
- [x] AC7: no requirement, AT, DEC or OI ID disappears. The CRLF files keep CRLF. No added line holds a `PM-nnn` reference.

## Changes

- `docs/requirements/06-delivery-and-acceptance.md` (CRLF):
  - Section 5.2: AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-91 and AT-92 get their planned increment. The AT-70–AT-90 and AT-100–AT-111 group rows split into one row for each test, each with its planned increment (DEC-50.1).
  - AT-95: "2 (team board in 3)" -> "2 (team board, comments and team change in 3, restore in 4)" (DEC-50.4).
  - AT-130: "2 (export running in 6, final in 7)" -> "2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7)" (DEC-50.3).
  - Three "Index revised 2026-12-20" notes with "Superseded by DEC-50.1", "DEC-50.3" and "DEC-50.4". One C note on the cases that leave Increment 2.
  - Section 6.2: one DEC-50 row.
- `docs/requirements/03-access-control.md` (CRLF): AT-111 "P: The administrator audit also records the suspension and the downgrade." -> "P: The administrator audit also records the suspension." with a "Superseded by DEC-50.5" note. Section 7.6: one DEC-50 row.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/074-i2-catalogue-answers.md` and `log/074-i2-catalogue-answers.md`.

Planned increments of the 03 tests:

| Increment entry | Tests |
|---|---|
| 1 | AT-20, AT-21, AT-23 |
| 2 | AT-17, AT-22, AT-89, AT-90, AT-108, AT-110, AT-111 |
| 2 (later parts in 3 or 4) | AT-15, AT-16, AT-18, AT-24, AT-38, AT-39, AT-41, AT-83, AT-86, AT-88, AT-92, AT-100, AT-102, AT-105, AT-106, AT-107 |
| 3 (later parts in 4, 5 or 6 where shown) | AT-70, AT-71, AT-72, AT-73, AT-75, AT-78, AT-79, AT-80, AT-81, AT-82, AT-84, AT-87, AT-101, AT-104 |
| 4 (later parts in 5 or 6 where shown) | AT-14, AT-19, AT-74, AT-76, AT-77, AT-85, AT-91, AT-103 |
| 5 | AT-43, AT-109 |

## Items for the approver

1. DEC-50.1 gives no values. This packet applies the TEST-01 rule with the sources that `log/074-i2-catalogue-answers.md` lists: the catalogue, the Increment rows of 06, DEC-37.12, DEC-45.15, DEC-47.2 and spec 065 (DEC-52.16).
2. Values that rest on the TEST-01 rule and the Increment rows alone. Please confirm:
   - AT-14 "4" and AT-19 "4": grant and owner management are in the Increment 4 row.
   - AT-20, AT-21 and AT-23 "1": the Okta adapter and the identity key are in the Increment 1 row. Real-Okta staging is in Increment 7. A "(final in 7)" part, as for AT-35, is possible.
   - AT-43 and AT-109 "5": viewer reports and dashboards are in the Increment 5 row.
3. AT-91 and AT-103 show "4" only. The Increment 4 row says "AT-91 ... pass", and the DEC-37.12 gate of R-004 is "Increment 4 acceptance, AT-103". Both tests also name dashboards, reports, PDF or CSV (Increments 5 and 6). A later entry can add those parts.
4. AT-110 and AT-111 show "2". The bootstrap exists from Increment 1, but the catalogue places both tests in Increment 2. This keeps the Increment 2 case set the same.
5. The split rows of AT-70–AT-90 and AT-100–AT-111 need a subject. The subjects use the catalogue headings where one exists. The others are new short descriptions of the 03 test text, for example "Task that leaves a team board" (AT-101).
6. The Increment rows of 06, section 2.3, do not change. The Increment 3 row names only the team-board parts of AT-95. DEC-50.4 names only the index entry.
7. 07 does not change. The DEC-50.21 table has no pattern for a done row.

## Not in this PR (Follow-ups)

- DEC-50.21 rows 2 to 7. These are the test-only packet, the AT-108 test packet and the purge invalidation harness packet. They also include the denied-writes test setup, the removal of `run_notification_purge()` and the AT-130 run on a quiet host.
- Spec 065 still shows catalogue Q3 and Q4 as pending (packet 068, item 9). The Increment 3 catalogue (I3-21) assigns these cases.
- 00-overview: the DEC ranges stop at DEC-47.

## Checks

- `make lint`: pass.
- `make test`: pass (exit 0). pytest 4235 passed, Vitest 44 files and 1005 tests passed, the web build and the no-eval check pass.
- `make changelog-check`: pass (5 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed.".
- Index script: 50 tests of 03, each with one row and a planned increment. The 23 catalogue parents start with 2.
- ID-loss script: no requirement, AT, DEC or OI ID lost in 06 or 03.
- CRLF script: the two CRLF files have no bare LF. The new files are LF.
- `git diff --name-only origin/main...HEAD`: the two requirement documents, the spec, the test plan, the PR draft, the fragment and the log file.
