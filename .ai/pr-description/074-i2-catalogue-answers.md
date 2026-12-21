## Summary

Spec: `docs/specs/074-i2-catalogue-answers.md`

This packet applies DEC-50.21, row 1: the catalogue answers DEC-50.1, DEC-50.3, DEC-50.4 and DEC-50.5 in 06-delivery-and-acceptance and 03-access-control. It decides nothing new. It changes no code. After it, AT-130.11–AT-130.13, AT-95.12–AT-95.14 and AT-111.8 are not Increment 2 cases.

- [x] AC1: the 06 index gives a planned increment for each 03 test (50 tests). No 03 row shows "—". The "Index revised (DEC-50.1)" note names the sources and keeps the old rows.
- [x] AC2: each of the 23 access parents of the catalogue, section 9.2, keeps its Increment 2 part. The entry shows that part as the first increment or as a part "in 2". Increment 1 parts from the test plans of packets 007, 008 and 009 show as the first increment. The later parts match the catalogue, section 10.
- [x] AC3: AT-130 shows the team board and two-board samples in 3 and the project page sample in 4 (DEC-50.3). AT-95 shows the comment and team-change parts in 3 and the restore part in 4 (DEC-50.4). Each keeps its old entry in a superseded note.
- [x] AC4: a C (DEC-50.3, DEC-50.4) note says that AT-130.11–AT-130.13 and AT-95.12–AT-95.14 are not Increment 2 cases.
- [x] AC5: the AT-111 P sentence names the suspension only, with a "Superseded by DEC-50.5" note. The sentence stays P.
- [x] AC6: the change tables of 06 (section 6.2) and 03 (section 7.6) each have one new DEC-50 row. 07 does not change.
- [x] AC7: no requirement, AT, DEC or OI ID disappears. The CRLF files keep CRLF. No added line holds a `PM-nnn` reference.

## Changes

- `docs/requirements/06-delivery-and-acceptance.md` (CRLF):
  - Section 5.2: AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-91 and AT-92 now show their planned increment. The AT-70–AT-90 and AT-100–AT-111 group rows split into one row for each test, each with its planned increment (DEC-50.1). Each entry names each later part with its increment (06, section 2.1).
  - AT-95: "2 (team board in 3)" -> "2 (team board, comments and team change in 3, restore in 4)" (DEC-50.4).
  - AT-130 (DEC-50.3). Old: "2 (export running in 6, final in 7)".
    New: "2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7)".
  - Three "Index revised 2026-12-20" notes with "Superseded by DEC-50.1", "DEC-50.3" and "DEC-50.4". One C note on the cases that leave Increment 2.
  - Section 6.2: one DEC-50 row.
- `docs/requirements/03-access-control.md` (CRLF), the AT-111 P sentence (DEC-50.5):
  - Old: "P: The administrator audit also records the suspension and the downgrade."
  - New: "P: The administrator audit also records the suspension."
  - A "Superseded by DEC-50.5" note keeps the old text. Section 7.6 has one new DEC-50 row.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/074-i2-catalogue-answers.md` and `log/074-i2-catalogue-answers.md`.

Round 2 (Codex review of `a9b8ea1`), section 5.2 rows:

- AT-22: "2" -> "1 (local grant of Contributor in 2)" (catalogue AT-22 heading, packet 007).
- AT-110: "2" -> "1 (bootstrap command in 2)". AT-111: "2" -> "1 (suspension, refused downgrade and recovery command in 2)" (test plan 007, catalogue).
- AT-14: "4" -> "1 (grant management in 4)" (test plan 008). AT-109: "5" -> "1 (dashboards and reports in 5)" (test plan 009).
- AT-91: "4" -> "4 (dashboards and reports in 5, PDF and CSV in 6)". AT-103: "4" -> "4 (PDF and CSV in 6)" (03 test text).
- AT-78: "3 (export jobs in 6)" -> "3 (archive revision checks in 4, export jobs in 6)" (DEC-46.4, DEC-52.5).
- Extra rows from the check of all 50 rows against the catalogue headings and test plans 007, 008 and 009:
  - AT-15: "2 (comments in 3)" -> "1 (tasks in 2, comments in 3)" (test plan 008).
  - AT-16: "2 (team board in 3)" -> "1 (My tasks and task create form in 2, team board in 3)" (test plans 008, 009).
  - AT-24: "2 (grant change in 4)" -> "1 (membership and role changes and suspension in 2, grant change in 4)" (test plans 007, 008).
  - AT-38 (test plan 008). Old: "2 (comments in 3, ...)".
    New: "1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4)".
  - AT-39: "2 (ownership transfer ...)" -> "1 (membership and downgrade in 2, ownership transfer and historical references in 4)" (test plans 008, 009).
  - AT-41 (test plans 008, 009). Old: "2 (team board and discussion in 3)".
    New: "1 (counts, project board and task routes in 2, team board and discussion in 3)".
  - AT-108: "2" -> "1 (browser cases in 2)" (test plan 007).
- The DEC-50.1 note names the packet 007, 008 and 009 test plans as a source, and the rule for later parts.
- Spec AC2 and its test plan check: each catalogue parent keeps its Increment 2 part. The AC5 check reads the live AT-111 sentence and the superseded note.

Planned increments of the 03 tests:

| Increment entry | Tests |
|---|---|
| 1 | AT-20, AT-21, AT-23 |
| 1 (later parts in 2 to 5) | AT-14, AT-15, AT-16, AT-22, AT-24, AT-38, AT-39, AT-41, AT-108, AT-109, AT-110, AT-111 |
| 2 | AT-17, AT-89, AT-90 |
| 2 (later parts in 3 or 4) | AT-18, AT-83, AT-86, AT-88, AT-92, AT-100, AT-102, AT-105, AT-106, AT-107 |
| 3 (later parts in 4, 5 or 6 where shown) | AT-70, AT-71, AT-72, AT-73, AT-75, AT-78, AT-79, AT-80, AT-81, AT-82, AT-84, AT-87, AT-101, AT-104 |
| 4 (later parts in 5 or 6 where shown) | AT-19, AT-74, AT-76, AT-77, AT-85, AT-91, AT-103 |
| 5 | AT-43 |

## Items for the approver

1. DEC-50.1 gives no values. This packet applies the TEST-01 rule with documented sources only. The sources are these:
   - the catalogue, the test plans of packets 007, 008 and 009, and the 03 test text
   - the Increment rows of 06
   - DEC-37.12, DEC-45.15, DEC-46.4, DEC-47.2, DEC-52.5 and spec 065 (DEC-52.16).
2. AT-19 "4": no source gives an earlier part. Owner management is in the Increment 4 row.
3. AT-20, AT-21 and AT-23 "1": test plan 007 covers them. The Okta assignment part of AT-23 is an Okta setting, and the real-Okta check is in Increment 7 (DEC-37.7, 06 Increment 7 row). A "(final in 7)" part, as for AT-35, is possible. This packet does not change these values.
4. AT-108 "1 (browser cases in 2)": test plan 007 covers a part in Increment 1, the sign-out purge and `no-store`.
   - The catalogue heading of AT-108 names all browser cases as the Increment 2 part. So the entry names them "in 2".
   - DEC-50.10 already defers AT-108.33 to the first packet that stores shared data in the browser.
   - This packet does not change that deferral or the AT-108 index entry for it.
5. The index entries use the catalogue "Increment 2 part" headings as a summary, for example for AT-16 and AT-39.
   - The individual catalogue cases stay Increment 2 cases, for example AT-16.6, AT-16.7, AT-39.2, AT-39.4 and AT-39.5.
   - No case other than the seven of DEC-50.3, DEC-50.4 and DEC-50.5 leaves Increment 2.
6. AT-78 "3 (...)": spec 065 plans the revision bump of each trigger in Increment 3. The Increment 4 row also names the "Contributors only" mark. The entry follows spec 065.
7. The split rows of AT-70–AT-90 and AT-100–AT-111 need a subject. The subjects use the catalogue headings where one exists. The others are new short descriptions of the 03 test text, for example "Task that leaves a team board" (AT-101).
8. The Increment rows of 06, section 2.3, do not change. The Increment 3 row names only the team-board parts of AT-95. DEC-50.4 names only the index entry.
9. 07 does not change. The DEC-50.21 table has no pattern for a done row.

## Not in this PR (Follow-ups)

- DEC-50.21 rows 2 to 7. These are the test-only packet, the AT-108 test packet and the purge invalidation harness packet. They also include the denied-writes test setup, the removal of `run_notification_purge()` and the AT-130 run on a quiet host.
- Spec 065 still shows catalogue Q3 and Q4 as pending (packet 068, item 9). The Increment 3 catalogue (I3-21) assigns these cases.
- 00-overview: the DEC ranges stop at DEC-47.

## Checks

- `make lint`: pass.
- `make test`: pass (exit 0). pytest 4235 passed, Vitest 44 files and 1005 tests passed, the web build and the no-eval check pass.
- `make changelog-check`: pass (5 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed.".
- Index script: 50 tests of 03, each with one row and a planned increment. Each of the 23 catalogue parents keeps its Increment 2 part.
- AT-111 script: the live P sentence names the suspension only. The old sentence is only in the superseded note.
- ID-loss script: no requirement, AT, DEC or OI ID lost in 06 or 03.
- CRLF script: the two CRLF files have no bare LF. The new files are LF.
- `git diff --name-only origin/main...HEAD`: the two requirement documents, the spec, the test plan, the PR draft, the fragment and the log file.
