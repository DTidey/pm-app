# Packet 068: DEC-52, the Increment 3 design answers

## 2026-12-20: numbering, markers, scope limits and test changes

- DEC-52 is the next free number. DEC-50 and DEC-51 are recorded. Section 5.31 follows section 5.30.
- DEC-52.1 to DEC-52.15 follow the numbering of spec 065, "Decisions for David". DEC-52.16 approves the design and build plan, as DEC-50.21 collected the work of DEC-50.
- Markers: a sentence is C only where an answer decides it. The "New" design statements of spec 065 are P, with the source "spec 065, DEC-52.16". The spec says that the DEC docs packet records them as P.
- Example: DEC-52.14 decides one grouped outbox event, expanded by the hub. That is C. The event name `field.values_changed` is a "New" name of the spec, so it is P.
- DEC-52.11: the brief says "Title and responsible team stay the only required inputs". KX-06 also requires a Project or Operational choice on a team board. The text says "No custom field is a required input" and keeps that choice, so the two rules do not conflict. The PR draft lists it for the approver.
- ON-02 and ON-03: DEC-52.9 decides the queue, the filter and the `needs_active_assignee` condition. These sentences change from P to C, with "Superseded by DEC-52.9" notes on the old marker. The report and CSV sentence of ON-03 stays P, because reports come in Increments 5 and 6.
- Section 12.1: DEC-52.13 adopts the P comment limit. The row keeps its old text, and a note says that only the comment part is C. Progress updates and action notes stay P.
- ARCHITECTURE.md 4.5: the lock order list is C (DEC-29.4). The field definition step is design detail of spec 065, so it is a P paragraph after the list, not a new list item. The PR draft lists it for the approver.
- ADR-0008: the marker paragraph of the contract table said "This ADR stays Proposed". It contradicts the new status, so it changes too, with a superseded note. The brief names only the status and "Validation result". This change is the minimum that keeps the ADR consistent.
- Out of scope on purpose: the P marker of the queue library in the 06 Increment 3 row, JOB-01 and ARCHITECTURE.md section 7. DEC-52 lists them under "Not changed by DEC-52" for a later docs packet.
- DEC ranges: the brief adds DEC-52 where DEC-51 appears. DEC-51 appears only in 07. 06 still gets DEC-01–DEC-52 in section 1, because this packet changes 06 and every earlier DEC that changed 06 updated that range. 00-overview stops at DEC-47 and does not change, as packet 061 decided for DEC-50.
- Spec and tests: `log/` is not under `docs/`, so `validate_pr.py` counts this packet as code. It then needs a spec, a test plan and a PR draft with the same prefix. Two doc tests pin the range DEC-51. The brief requires the range DEC-52, so the assertions change, as packet 061 did. The brief listed tests as out of scope. The PR draft names this deviation.
- Spec 065: only the I3-12, I3-15 and AT-56 rows get an "Answered 2026-12-20, DEC-52.11" note. The design text of section f ("task creation stays unchanged") stays, as the brief asks.
- No PM-nnn reference is in an added line.

## 2026-12-20: round 2, review findings and David's answers

- David allowed the two docs test changes as a scope exception, as for packet 061. David kept the KX-06 Project or Operational choice on team boards. DEC-52.11, KX-06 and CF-05 now state the required inputs directly. The KX-06 superseded note quotes the old text, so the plain rule stands in the C sentence before it.
- Grouped CF-10 frames: spec 065, round 8, needs both current task access and originating-scope access for the same task. Round 1 wrote it for column frames only. ARCHITECTURE.md 6.1 and ADR-0009 now apply it to column frames and task-page frames.
- ADR-0008 gate: point 8 failed, but its case is an export case. The gate now applies to each job kind. The old sentence is in a "Superseded by DEC-52.1" note.
- Section 7.2: the purge rows named the `default` queue and two relay consumers. DEC-45.3 removed the live consumer, and spec 065 keeps the purges in the API process. The rows now say so, with "Superseded by DEC-52.16" notes. The start-up catch-up row covers the worker tasks only.
- CF-10 retries: a completed third run marks the row `done`. The periodic check reads only rows in `dispatched` or `running` whose job ended or is missing.
- CF-11 refers to the DEC-52.13 limits in section 12.1, so the values have one source.
