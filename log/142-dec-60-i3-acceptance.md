# Packet 142: DEC-60, Increment 3 acceptance

## 2026-12-28: numbering, sources and placement

- DEC-60 is the next free number. No "DEC-60" text exists in the repository before this packet, and no "reserved" line names it. Section 5.39 follows section 5.38 (DEC-59).
- Failed tests of attempt 1: `grep` finds neither `e2e/tests/live-notifications.spec.ts` nor `e2e/tests/manual-m4-live.spec.ts` in the Increment 3 catalogue or the run record. So no Increment 3 case cites them. The rule "A case fails when one run on the acceptance commit fails" (run record, section 3) therefore makes no case Fail.
- Counts: a script read the state cell of each case row in sections 9, 10.8 and 10.9 of the run record. Rows of 10.8 and 10.9 replace the first-run state. With the first-run state of the five manual cases, it gives 548 first-run cases: 448 Pass, 5 Manual pending and 95 Gap. The rerun gives 671 cases: 608 Pass, 61 `E2E` evidence open and 2 Gap. This agrees with sections 10.4 and 11.3. With DEC-60.1 and DEC-60.2: 671 Pass. By parent: 32 all Pass, 24 Pass and `E2E` open, 1 with Gap (AT-130). After DEC-60: 57 of 57 all Pass.
- Run record: section 10.7 lists the 61 cases as one row, so one grouped answer block follows the table there. Sections 10.8 and 10.9 get a one-line pointer each, not 61 row edits. The state column stays, as in packet 131.
- Acceptance record: section 11.7 is a list of states. The closed marks append "Closed by DEC-60.n (2026-12-28)" to the state cell. The state text before the mark stays, so the run result of section 11 is still readable.
- Item 32: section 3.3 counts AT-11.2 only among the 18 cases. AT-11.5 was Gap on `c702e18` and is Pass on `ac06552` by its own test. Section 12 keeps "the 18 cases" and states both totals.
- 06: the C (DEC-60.6) note goes at the end of the Increment 3 row of section 2.3. It follows the C (DEC-55.2) note in the same cell.
- Tests: the two doc tests pin the DEC-59 ranges. Only the range strings change, as the brief allows.

## 2026-12-28: review round 2

- Option letters: the "A" of the answers is the letter of the question in chat, not a section 11.8 option. So no mismatch exists, and the approver item is removed.
- DEC-60.1 and section 12.1 now give the answers in the words of David Tidey. No sentence says which options an answer uses.
- A bracket names a section 11.8 option only where the option text matches. Items 2, 3 and 5 match options B, A and A.
- Item 1 has no bracket. Option B of item 1 asks for a new run ID, and attempt 2 keeps the same run ID.
- Item 4: section 11.8 gives no options for it. So "A, confirmed" is now "confirmed".
- Run record, section 1: the old catalogue bullet keeps its text in a "Superseded by DEC-60.5" note. The DEC-60.5 bullet replaces it.
- First-run counts: section 9 of the run record shows the five manual cases as Pass, because packet 140 copied the sessions. With their first-run state (Manual pending), the script gives 448 Pass, 5 Manual pending and 95 Gap. This agrees with sections 3.3 and 11.3 of the acceptance record.
