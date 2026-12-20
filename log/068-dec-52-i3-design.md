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

## 2026-12-20: round 3, purges, lock order and markers

- Purges: some passages still put the purges on the worker or after two relay consumers. These are the ARCHITECTURE.md `outbox` row, the 16.1 N-009 item and ADR-0008 ("Context", items 4 and 5). Spec 065 keeps the outbox, notification and session purges in the API process. `purge_outbox()` keeps the rows after the jobs consumer cursor. Each passage now says so as P (spec 065, DEC-52.16), with "Superseded by DEC-52.16" notes. The DEC-45.17 C sentences do not change.
- The N-009 rows of the change logs (sections 19 and 20) and the R-017 row are history. They stay as they are. The 16.1 N-009 item states a current check, so it changes.
- Lock order: the 4.5 P note now also places the `field_change` row of the CF-10 job. It comes after the `field_definition` row and before the task rows (spec 065, section g, steps 6 and 7). The other new locks of spec 065 follow the C list: projects, board columns, task rows in ID order, and comment rows as other rows.
- ADR-0008 gate: DEC-52.1 decides only the acceptance, CF-10 as the first job and the export fixes in Increment 6. That sentence stays C. The gate for each job kind and the point lists are P (spec 065, DEC-52.16). The old gate sentence is only in the superseded note.
- DEC-52.13: section 12.1 already holds C limits, for example the initial column load (KX-04) and the nonblank title. The text now says that the remaining proposed (P) limits stay P. The 01 row note and the CF-11 note name only the DEC-52.13 limits, so they stay.
- Marker audit: each C (DEC-52.n) sentence of this packet repeats an answer. One exception: "Dependabot covers it" in ARCHITECTURE.md 3.2 comes from the "Changes" line of the spec, not from the answer. It is now P.
- DEC-50.3 and DEC-50.4 already place two AT-130 samples (team board, two boards) in Increment 3. They also place the AT-95 comment and team-change cases there. The PR draft records this. The I3-21 packet assigns them. Spec 065 and DEC-52.16 do not change.

## 2026-12-20: round 4, clean-up, validation text, summaries and sentence length

- ADR-0008 item 8 now states the P exception of spec 065: the clean-up keeps every job row that an active `field_change` names. The old sentences still apply, so they stay live.
- ARCHITECTURE.md section 7: the introduction said that the workers run all background work. It now names the durable jobs and the periodic tasks, and the API process for the purges. The notification retention purge has its own row with the DEC-45.17 trigger words.
- ADR-0008 "Validation result": "Point 8 is in the range 2–9 of the rule above" pointed to the superseded gate. It now says that point 8 gates the export jobs, not CF-10 (P). The old sentence is in the "Superseded by DEC-52.1" note.
- Register: "Dependabot covers it" in DEC-52.2 is now P, as in ARCHITECTURE.md 3.2. The section 2 policy summary lists the DEC-52.13 limits as C.
- Grep hits for "all background work", "nightly", "notification retention purge", "purges once at start-up" and "range 2–9": refer to this list. ADR-0008 "Context" said "nightly retention and job-table clean-up". It now names only the job-table clean-up and points to the API purges. The hits on nightly rank repair, backups and dated change-log rows are not about purges, so they stay.
- Summaries: 00-overview and 06 have no line that lists decided field limits or DEC-52 content. The 07 section 2 summary was the only one.
- Two sentences of round 2 and 3 had 27 words. They are now split. The 25-word check ran over every sentence that this packet added.
- The PR draft asks the I3-04 packet to confirm that a random key in the history state fits AC-29 rule 10.

## 2026-12-20: round 5, purges, client purge, marker scope and the test result

- ADR-0009 gets a P bullet: when the jobs consumer exists, the outbox purge keeps the rows after its cursor. It uses the words of ARCHITECTURE.md 5.5. Decision item 7 keeps its schedule and its 24-hour value, so it has no superseded note.
- ADR-0009 and ARCHITECTURE.md 6.1 now state the client purge of a `comments` change from spec 065, section b. The client drops the cached comment pages and link preview, raises its purge generation and discards older responses.
- ON-03: Decision 9 A decides the flag, its condition and the board filter value. It does not decide the archive scope. "applying the selected archive scope" is now a separate P sentence. "in authorised task views" left the C sentence, because the P sentence after it already says it. The superseded note quotes the old sentence exactly.
- Marker audit: every other C (DEC-52.n) sentence repeats the option words or the spec text that the option names. Only ON-03 changed. ON-02 stays, because spec 065, section e, names the administrator list as the content of Decision 9 A.
- CF-10 `done`: only the run that passes the fencing check and commits the field change marks the row `done`. An obsolete run can complete its Procrastinate job without the change (spec 065, section g).
- Consistency hits: the `comments` change is in ADR-0009 and ARCHITECTURE.md 6.1. The outbox purge is in ARCHITECTURE.md 5.1, 5.5, 7.2 and 16.1 and ADR-0008 item 5, and now in ADR-0009. The `done` state is in ARCHITECTURE.md 5.2 (state list) and 7.2. All agree with spec 065, sections b and g.
- The round 2 log entry says "a completed third run marks the row done". That entry is history. This entry states the corrected rule.
- Test result: the round 5 `make test` run passed (exit 0): pytest 4235, Vitest 1005, build and no-eval check. The round 4 run had one Vitest timeout under load. The PR draft now records both runs.

## 2026-12-20: round 6, outbox purge phase and DEC-52.1 marker scope

- Outbox purge: before the jobs consumer exists, it has no cursor. The 7.2 row now states the 24-hour rule as C (DEC-45.10, DEC-45.17). The cursor condition is P (spec 025, section c) and applies only when the jobs consumer exists. The words follow section 5.5. The existing superseded note stays.
- The same condition now qualifies the cursor sentence in these places:
  - the ARCHITECTURE.md `outbox` row (5.1)
  - the 16.1 N-009 item
  - ADR-0008 item 5
  - the section 19 row
  - the ADR-0009 history row
  - the PR draft
- Section 5.5 and the ADR-0009 additions bullet already had it.
- DEC-52.1 marker scope: Decision 1 A accepts ADR-0008 and builds the `worker` service with Procrastinate and the relay jobs consumer. CF-10 as the first job and the export timing come from spec 065, section g. They are now P (spec 065, DEC-52.16).
- Markers changed: ADR-0008 "Validation" gate sentence and "Validation result" first-job sentence, ARCHITECTURE.md 3.2 and 7.2 (CF-10 first job), and two bullets of the DEC-52.1 record in 07. The ADR-0008 status row, the contract-table paragraph and the 12.1 `worker` row keep C, because they repeat the option words.
- KX-07 store key: a P sentence in ARCHITECTURE.md 6.6 points to PR open item 10. The I3-04 packet confirms the key against AC-29 rule 10 or asks for a DEC.
- Test plan: one Manual AC6 row reads the DEC-52 entries in 07 and the 06 range.
- Test result: the round 6 `make test` run on the final text passed (exit 0): pytest 4235, Vitest 1005, build and no-eval check.

## 2026-12-20: Hermes edit after the round 6 review (David, option A)

- OI-12 and OI-13 sentence in 07 and in spec 065: the Alembic migration role creates the Procrastinate schema. The worker needs connections and its runtime grants.
- The cursor sentence of round 6 is now a list (STE length).
