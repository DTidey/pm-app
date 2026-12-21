# Packet 074: apply the Increment 2 catalogue answers

## 2026-12-21: values, sources, scope limits

- DEC-50.1 decides that each 03 test has a planned increment in the 06 index. It gives no values. The values apply the TEST-01 rule (C): a part maps to the first increment that delivers its feature and its fixture data.
- Rule 1: the 23 access parents of the catalogue, section 9.2, keep 2 as their first increment. Their later parts come from the catalogue, section 10. This keeps the Increment 2 case set the same, except for the cases that DEC-50 names.
- Rule 2: a test that an Increment row of 06, section 2.3, names takes that increment. AT-91 is "4" (Increment 4 row). AT-92 is "2 (team board in 3)" (Increment 2 row and DEC-45.15).
- Rule 3: spec 065, "Acceptance tests and the parts that Increment 3 owns", is the approved Increment 3 plan (DEC-52.16). It gives AT-70–AT-73, AT-75, AT-78–AT-82, AT-84, AT-87, AT-101 and AT-104 their Increment 3 parts. Its "Cases with no packet in Increment 3" list gives AT-72 (reports in 5) and AT-74, AT-76 and AT-77 (Increments 4 and 5).
- Rule 4: the replacement gates of DEC-37.12 give AT-103 (Increment 4) and AT-78 (exports in 6). DEC-45.15 gives AT-101 and AT-104 (Increment 3).
- Rule 5 applies the TEST-01 rule with the Increment rows alone. The PR draft lists these values for the approver:
  - AT-14 and AT-19: grant and owner management, Increment 4
  - AT-20, AT-21 and AT-23: identity key and Okta adapter, Increment 1
  - AT-43 and AT-109: viewer reports, Increment 5.
- AT-91 and AT-103: the explicit sources say Increment 4. Both tests also name dashboards, reports, PDF or CSV, which come in Increments 5 and 6. The entries follow the sources literally. The PR draft asks the approver about the later parts.
- AT-76: the PDF and CSV parts are in 6 by the Increment 6 row. AT-87: the withdrawn progress update and the project page are in 4 by the Increment 4 row and spec 025.
- Group rows: the AT-70–AT-90 and AT-100–AT-111 rows had room for one value only. They split into one row for each test. The subjects use the catalogue headings where one exists. The other subjects are short descriptions of the 03 test text. The old rows are in the "Superseded by DEC-50.1" note, with `|` escaped.
- AT-95 and AT-130: only the index entries change, as DEC-50.3 and DEC-50.4 state. The AT-130 text keeps its DEC-47.5 note. The Increment rows of section 2.3 do not change, because DEC-50 names only the index.
- A C (DEC-50.3, DEC-50.4) note after the index notes states that AT-130.11–AT-130.13 and AT-95.12–AT-95.14 are not Increment 2 cases. DEC-50.3 and DEC-50.4 decide this directly.
- AT-111: the P sentence changes to "the suspension" only and stays P. DEC-50 changes no P part to C. The revision mark and the superseded note go at the end of the cell, after the DEC-41 note, so the existing marks do not change.
- Dates: the revision marks use 2026-12-20, the DEC-50 decision date, as the DEC-47 notes used the DEC-47 date.
- 07: the DEC-50.21 table and the DEC-47.18 table have no column or note that marks a row as done. So 07 does not change, as the brief asks.
- No doc test reads the changed text, so no test changes.

## 2026-12-21: round 2, every documented stage in the access rows

- Codex review of `a9b8ea1`: some entries dropped a documented stage. 06, section 2.1, asks for the increment of each part in the index. So each entry gives the first increment and names each later part.
- Round 1 rule 1 kept 2 as the first increment of every catalogue parent. That hid the Increment 1 parts of the packet 007, 008 and 009 test plans. The new rule keeps each Increment 2 part, as the first value or as a part "in 2".
- Increment 1 parts added from the test plans:
  - test plan 007: AT-22 (first admission), AT-24 (suspension), AT-108 (sign-out purge and `no-store`), AT-110 (bootstrap) and AT-111 (recovery command)
  - test plan 008: AT-14, AT-15, AT-16, AT-24, AT-38, AT-39 and AT-41
  - test plan 009: AT-16, AT-39, AT-41 and AT-109.
- The Increment 2 parts use the words of the catalogue headings, for example "local grant of Contributor in 2" for AT-22.
- AT-91 and AT-103: the 03 test text names dashboards and reports (AT-91) and PDF and CSV (both). These parts now show in 5 and 6.
- AT-78: the test repeats for the task, project and bulk archive. DEC-46.4 and DEC-52.5 place the archive writes in Increment 4.
- AT-108 is an extra row of the generalising check. The catalogue heading of AT-108 names all browser cases as the Increment 2 part. So the entry names them "in 2". DEC-50.10 already defers AT-108.33, and this packet does not change that deferral. The PR draft lists it for the approver.
- No Increment 2 part leaves Increment 2. Only the seven cases of DEC-50.3, DEC-50.4 and DEC-50.5 leave.
- Spec AC2 and its check change: a catalogue parent keeps its Increment 2 part. The AC5 check reads the live AT-111 sentence and the superseded note, not a count.

## 2026-12-21: round 3, sentence length and approver items

- Codex review of `7b0eee1`: three added sentences were over 25 words. A word count of every added sentence found more, in table cells and list items too.
- The split sentences are in the PR draft, the spec, the test plan and this log. "Old" and "New" lines replace the long "->" lines.
- Added text now uses "have" or "show" where it meant "become" or "receive".
- Two long segments stay. Both are old text quoted word for word in a superseded note: the old 06 group rows and the AT-111 revision marks. A superseded note must keep the old text.
- The 06 index values do not change in this round. 06 and 03 do not change.
- The PR draft states the AT-108 catalogue heading exactly, and the DEC-50.10 deferral of AT-108.33.
- A new approver item: the index entries summarise the catalogue headings. The individual catalogue cases stay Increment 2 cases.
