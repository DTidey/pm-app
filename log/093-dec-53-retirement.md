# Packet 093: DEC-53, team retirement and tasks of a closed project

## 2026-12-23: numbering, the rule, markers and scope

- DEC-53 is the next free number. Section 5.32 follows section 5.31 (DEC-52).
- The brief says "a Completed or archived project". The code (`blocks_retirement()`, `OPEN_LIFECYCLE`) also leaves out a Cancelled project. The brief asks for the rule as the code states it, so DEC-53.1 names Completed, Cancelled and archived projects. The PR draft lists this for the approver.
- 01 section 5.1 uses "Closed or archived project" with the LIF-03 meaning of "Closed", so the sentence stays under 25 words.
- Marker dates: earlier DECs use the date of the record in their "added" and "revised" marks, and the decision date in the record fields. DEC-53 does the same: marks 2026-12-23, decision 2026-12-22.
- The version line and the section 5 heading get no inline mark, as for DEC-52.
- DEC-41.1 row: an added C (DEC-53.1) exception, not a replacement. The row records the 2026-12-07 answer, so its text stays.
- DEC-43 row and the DEC-43 sentence of 01: "A retired team has no outstanding tasks, so Done is the only column ..." is no longer true. The reason sentence changes, with a superseded note. The DEC-43 rule does not change.
- 00-overview: unchanged. The glossary term "Outstanding task" serves the reports and ON-03. Its DEC-41.1 summary is a record of the 2026-12-07 answer. DEC-52 also left 00-overview unchanged.
- 06: unchanged. DEC-53 changes no text there, so its DEC range stays at DEC-52, as for DEC-48 to DEC-51.
- Spec 065 section a says that a retired team board shows Done tasks only. That is not true after DEC-53.1. The brief allows only a decision log line in spec 065, so the PR draft lists it as a follow-up.
- Tests: the brief puts test changes out of scope. The two doc tests pin the DEC-52 ranges, so they fail when the ranges move. They change to DEC-53, as packet 068 did. The PR draft lists this for the approver.
