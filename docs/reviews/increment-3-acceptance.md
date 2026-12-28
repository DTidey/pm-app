# Increment 3 acceptance check and review record

| | |
|---|---|
| **Document** | `docs/reviews/increment-3-acceptance.md` |
| **Packet** | 118 (`docs/specs/118-i3-acceptance-run.md`), build plan row I3-23 of spec 065 |
| **Date** | 2026-12-25 |
| **Acceptance commit** | `c702e18` (merge of PR #180, packet 114), the first run (sections 1 to 10) |
| **Rerun** | `ac06552` (merge of PR #204, packet 140), 2026-12-28, packet 141 (`docs/specs/141-i3-acceptance-rerun.md`), section 11 |
| **Status** | Evidence for the approver. This record decides nothing. David Tidey accepted Increment 3 on 2026-12-28 on `ac06552` (DEC-60.6). Section 12 gives the answers (revised 2026-12-28, DEC-60) |
| **Approver** | David Tidey (DEC-37.1) |
| **Run record** | `docs/reviews/increment-3-catalogue-run.md` (packet 118) |
| **Manual sessions** | `docs/reviews/increment-3-manual-sessions.md` (packet 118) |

## 1. Purpose, scope and status

Spec 065 is the approved Increment 3 plan (DEC-52.16). Its build plan row I3-23 runs the Increment 3 catalogue and records the evidence. This record gives that evidence on one acceptance commit, `c702e18`.

- It shows the state of the Increment 3 entry conditions and of the feature acceptance rule.
- It shows the state of each deliverable of the Increment 3 row of 06, section 2.3.
- It gives the counts of each parent test, from the run record.
- It gives the measurements of AT-130, FIX-02 and the CF-10 job.
- It groups the gaps by a proposed closing packet.
- It lists the items for the approver.

This record decides nothing. It changes no requirement, marker, decision, test or case text. A gap in this record is a fact about main. It is not a defect of this record.

### 1.1 Sources

- 06-delivery-and-acceptance: sections 2.1, 2.2, 2.3 (Increment 3 row) and 2.4, the index in section 5.2 and the test bodies.
- 03-access-control, section 5: the access tests.
- 07-decision-register: DEC-45.15, DEC-47.7, DEC-47.11, DEC-50.2 to DEC-50.4, DEC-52 and DEC-54.
- Spec 065: the build plan, the acceptance mapping and section g.
- `docs/acceptance/increment-3-catalogue.md` (packet 115): 51 parents and 548 child cases.
- The specs, test plans and PR drafts of packets 068 and 075 to 116. The measurement records of packets 112 and 114.

### 1.2 Build packets on the acceptance commit

Every build packet of spec 065 is on `c702e18`.

| Row of spec 065 | Packets and PRs |
|---|---|
| I3-00 DEC docs packet | 068 (#122) |
| I3-01 Team board read API | 075 (#125) |
| I3-02 Team board screen | 076 (#126) |
| I3-03 and I3-04 Team board drag, reorder and KX-07 position | 079 (#128) |
| I3-05 Live team board | 081 (#134), 090 (#154), 091 (#155) |
| I3-06 Comments API | 077 (#131) |
| I3-07 Comments screen | 082 (#136) |
| I3-08 Status and comment notifications | 088 (#152) |
| I3-09 Bulk actions API | 087 (#138), 089 (#153) |
| I3-10 Bulk selection and retirement checklist | 096 (#159) |
| I3-11 Field definitions API | 084 (#133) |
| I3-12 Field values API | 086 (#135) |
| I3-13 Person fields and picker | 094 (#158), 102 (#163) |
| I3-14 Field administration screens | 099 (#162) |
| I3-15 Task page and card fields | 100 (#165), 102 (#163) |
| I3-16 Board field filters and sort API | 097 (#160) |
| I3-17 Board field filters and sort screen | 109 (#174) |
| I3-18 Job worker foundation | 104 (#168) |
| I3-19 CF-10 job | 110 (#175), 113 (#177), 114 (#180), 116 (#179) |
| I3-20 FIX-01 and FIX-02 data and measurement | 112 (#176) |
| I3-21 Increment 3 atomic catalogue | 115 (#178) |
| I3-22 AT-101 validation packet | 095 (#161) |

Packets 073, 078, 080, 083, 085, 092, 093, 098, 101, 103, 105 to 108 and 111 also merged between packet 075 and the acceptance commit. They are Increment 2 close-out, test, tooling or docs packets.

### 1.3 Parallel packet that is not on the acceptance commit

- Packet 117 (field change state on the task page, field list refresh) runs at the same time as this packet. It is not on `c702e18`, and this record does not read its files.
- Its scope touches the CF-10 pending state on screen (spec 065, section g) and the field administration screens. These are near AT-58 and the screen cases of AT-54 and AT-57. No case of the catalogue names the task page pending state.
- We recommend a rerun of the cited tests of AT-54, AT-57 and AT-58 on the next acceptance commit after packet 117 merges.

## 2. How to read this record

### 2.1 Evidence

- The run record holds the state of each of the 548 child cases, with the cited test of each Pass case.
- `make test` and `make e2e-dev` ran on the worktree of packet 118. The packet changes no code or test, so these runs are runs on `c702e18`. The run record, section 2, gives the counts.
- A Playwright case cites the local run and `E2E` run 51808712067 on `c702e18` (DEC-47.11). That run ended with success.
- `CI` run 51808712030 on `c702e18` ended with failure. One Vitest focus test that no case cites failed (item N2).

### 2.2 Status values

| Status | Meaning |
|---|---|
| Pass, Fail, Manual pending, Gap, Deferred | The case states of the run record, section 3 |
| Built | Main has the deliverable, and its cases have evidence |
| Built, cases open | Main has the deliverable, but some of its cases are Gap or Manual pending |
| No parent | The deliverable has no acceptance test. Its packet tests are information only (catalogue section 8, Q2) |
| Measured | A measurement record gives a number against a target |

## 3. Increment 3 gate status

06 names no separate gate for Increment 3. The entry conditions are in section 2.2, and the exit rule is the feature acceptance rule of section 2.1.

### 3.1 Entry conditions (06, section 2.2)

| Condition | State | Source |
|---|---|---|
| CF-04 to CF-14 and AC-23 to AC-26 approved before Increment 3 begins | Met | DEC-31.4, except the parts of 07, section 5.10 |
| CF-15 approved before Increment 3 begins | Met | DEC-31.4 |
| CF-16, CF-17 and D-06 approved before Increment 3 begins | Met | DEC-37.3 |
| The approved Increment 3 plan | Met | DEC-52.16, spec 065 |

OI-12 and OI-13 stay open (DEC-52, "Findings and open items"). They concern the database roles and the worker connections on the central instance. They are not acceptance cases.

### 3.2 Replacement gates moved to Increment 3 acceptance (DEC-45.15)

| Finding | Increment 3 part | Cases | State on `c702e18` |
|---|---|---|---|
| R-001 (DEC-37.13), AT-100 | The team board run | AT-100.4 to AT-100.6 | 2 Pass, 1 Gap (AT-100.5) |
| R-002 and N-005 (DEC-37.12), AT-101 | AT-101 as written, with its project-link and reconnect cases | AT-101.1 to AT-101.12 | 12 Pass |
| R-005 (DEC-37.12), AT-104 and AT-92 | The whole of AT-104 and the team board part of AT-92 | AT-104.1 to AT-104.10, AT-92.14 to AT-92.25 | AT-104: 6 Pass, 4 Gap. AT-92: 12 Pass |
| R-014 (DEC-37.11), AT-107 | The team board part | AT-107.10 to AT-107.20 | 10 Pass, 1 Gap (AT-107.17) |
| N-002 (DEC-37.13), AT-106 | The bulk team change | AT-106.13 to AT-106.24 | 8 Pass, 4 Gap (AT-106.21 to AT-106.24, Q3) |

### 3.3 Feature acceptance rule

06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14): "An increment is accepted when every atomic child case mapped to it passes." The run of the catalogue on `c702e18` gives these totals:

| State | Child cases on `c702e18` |
|---|---|
| Pass | 448 |
| Fail | 0 |
| Manual pending | 5 |
| Gap | 95 |
| Deferred | 0 |
| **Total** | **548** |

- 447 cases cite a test on main. Every cited test passed. AT-60.8 also passes with a test of packet 114 (run record, section 6).
- 5 cases wait for the manual sessions of David: AT-31.10 to AT-31.13 and AT-31.17.
- 95 cases have no evidence on main for the whole expected outcome. Section 8 groups them by a proposed closing packet.
- No case is Deferred. Catalogue section 10 holds 38 parts of later increments. They give no case.

Pass cases that rest on a reading for David (section 9.2). These 18 cases stay Pass unless David reads the rule differently. No state or count changes:

- item 9: AT-106.16 and AT-106.20
- item 11: AT-29.3 and AT-29.6
- item 15: AT-58.5 and AT-58.6
- item 21: AT-80.4 and AT-81.1 to AT-81.5
- item 24: AT-97.25 and AT-97.26
- item 25: AT-61.5, AT-61.10 and AT-61.21
- item 32: AT-11.2.

The rule is not met. 100 cases are not Pass.

TEST-01 also says that a parent test passes only when every child case passes, including the cases of other increments. Increment 2 acceptance is not recorded in 07 yet (item N4). So no parent with an Increment 2 part has a final verdict.

## 4. Increment 3 deliverables

The deliverables come from the Increment 3 row of 06, section 2.3.

| Deliverable (06 text) | Status | Packets | Cases on `c702e18` |
|---|---|---|---|
| Mixed team boards | Built, cases open | 075, 076, 079, 081, 095 | AT-04: 9 of 10 Pass. AT-06: 4 of 4 Pass. AT-62 team board part: 7 of 17 Pass |
| Comments | Built, cases open | 077, 082 | AT-08: 14 of 15 Pass. AT-29: 10 of 11 Pass. AT-31 comment journey: 3 Pass, 5 Manual pending |
| Comment/status notification completion | Built, cases open | 088 | AT-64 comment part: 2 of 3 Pass. The status notification has no parent (catalogue section 8, Q2) |
| Task-change history | Built | 077, 086, 087, 110, 114 | No separate parent. AT-60 covers the custom field activity: 15 of 20 Pass |
| Approved bulk actions | Built, cases open | 087, 089, 096 | AT-106 bulk team change: 8 of 12 Pass. Bulk assignee replacement has no parent (Q2) |
| Owner/assignee handover support | No parent | 096 | ON-02 and ON-03 have no parent (Q2) |
| Custom field definitions and values for both tiers on tasks, nine types | Built, cases open | 084, 086, 094, 100, 102 | AT-54: 11 of 11. AT-55: 42 of 44. AT-56: 13 of 13. AT-70: 10 of 10. AT-71: 7 of 10. AT-73: 2 of 6 |
| Administration screens for field definitions | Built | 099 | Screen cases of AT-54, AT-57 and AT-59 |
| The durable job worker runs select-option removal mapping (CF-10) | Built, cases open | 104, 110, 113, 114, 116 | AT-58: 11 of 16 Pass. Section 6.3 gives the lock window |
| One shared task operates across boards without duplicate counts | Built, cases open | 075, 079 | AT-09: 6 of 8 Pass. AT-11: 4 of 5 Pass |
| Selected notifications respect current access | Built | 077, 088 | AT-29.4 and AT-64.16 Pass |
| Inactive ownership/assignment and bulk cases pass | Built, cases open | 087, 094, 096 | AT-80: 6 of 6. AT-81: 5 of 5. AT-106: 8 of 12. The inactive owner list has no parent (Q2) |
| Custom field validation, retire/restore, type change, limit, activity, board filter and promotion cases pass for tasks (AT-54 to AT-61) | Built, cases open | 084, 086, 097, 099, 109, 110 | AT-54 to AT-61: 129 of 146 Pass. Section 5 gives each parent |
| Board Sort by on custom fields (KX-11, CF-15) | Built, cases open | 097, 109 | AT-97: 26 of 29 Pass |
| AT-97 (custom fields) and AT-99 (no reminders or notifications) pass | Built, cases open | 097, 109, 086 | AT-97: 26 of 29. AT-99: 14 of 19 |
| Person-field cardinality and the person picker (CF-16) | Built, cases open | 094, 102 | AT-122: 21 of 22 Pass |
| Custom values on a project move (CF-17) | Built, cases open | 086 | AT-123: 16 of 17 Pass. AT-82: 1 of 7 Pass |
| Option removal mapping in one transaction (CF-10) | Built, cases open | 110, 114 | AT-58.13 and AT-58.14 are Gap: no test fails a job part way or reads during the job |
| AT-122 and AT-123 pass | Built, cases open | 094, 086 | AT-122: 21 of 22. AT-123: 16 of 17 |
| The team-board parts of AT-95 and AT-139 pass | Built, cases open | 079 | AT-95: 16 of 18 Pass. AT-139: 10 of 10 Pass |

Other Increment 3 items:

- KX-07 usable position (DEC-47.17, DEC-52.15): built by packet 079. No parent (Q2). The Playwright test "KX-07 usable position: Back to board restores the loaded pages and the scroll position" passed in the local run.
- AT-130 team board and two-board samples (DEC-50.3): Gap. Section 6.1 gives the reason.
- The create form shows only the task fields that the creator can write (DEC-52.11): no test names it (catalogue open item 14).

## 5. Parent tests with an Increment 3 part

The counts cover the Increment 3 child cases of each parent. A parent passes only when all its child cases of every increment pass (TEST-01).

| Parent | Pass | Fail | Manual pending | Gap | Deferred | Total | Cases that are not Pass |
|---|---|---|---|---|---|---|---|
| AT-04 | 9 | 0 | 0 | 1 | 0 | 10 | AT-04.10 |
| AT-06 | 4 | 0 | 0 | 0 | 0 | 4 | |
| AT-08 | 14 | 0 | 0 | 1 | 0 | 15 | AT-08.6 |
| AT-09 | 6 | 0 | 0 | 2 | 0 | 8 | AT-09.5, AT-09.8 |
| AT-10 | 8 | 0 | 0 | 1 | 0 | 9 | AT-10.1 |
| AT-11 | 4 | 0 | 0 | 1 | 0 | 5 | AT-11.5 |
| AT-29 | 10 | 0 | 0 | 1 | 0 | 11 | AT-29.11 |
| AT-31 | 3 | 0 | 5 | 0 | 0 | 8 | AT-31.10 to AT-31.13, AT-31.17 |
| AT-95 | 16 | 0 | 0 | 2 | 0 | 18 | AT-95.13, AT-95.27 |
| AT-139 | 10 | 0 | 0 | 0 | 0 | 10 | |
| AT-62 | 7 | 0 | 0 | 10 | 0 | 17 | AT-62.24, AT-62.25, AT-62.29 to AT-62.35, AT-62.37 |
| AT-64 | 2 | 0 | 0 | 1 | 0 | 3 | AT-64.15 |
| AT-130 | 0 | 0 | 0 | 2 | 0 | 2 | AT-130.11, AT-130.13 |
| AT-54 | 11 | 0 | 0 | 0 | 0 | 11 | |
| AT-55 | 42 | 0 | 0 | 2 | 0 | 44 | AT-55.23, AT-55.35 |
| AT-56 | 13 | 0 | 0 | 0 | 0 | 13 | |
| AT-57 | 12 | 0 | 0 | 1 | 0 | 13 | AT-57.10 |
| AT-58 | 11 | 0 | 0 | 5 | 0 | 16 | AT-58.7, AT-58.8, AT-58.12 to AT-58.14 |
| AT-59 | 5 | 0 | 0 | 2 | 0 | 7 | AT-59.5, AT-59.7 |
| AT-60 | 15 | 0 | 0 | 5 | 0 | 20 | AT-60.4, AT-60.16 to AT-60.18, AT-60.20 |
| AT-61 | 20 | 0 | 0 | 2 | 0 | 22 | AT-61.7, AT-61.22 |
| AT-97 | 26 | 0 | 0 | 3 | 0 | 29 | AT-97.36, AT-97.41, AT-97.42 |
| AT-99 | 14 | 0 | 0 | 5 | 0 | 19 | AT-99.15 to AT-99.19 |
| AT-122 | 21 | 0 | 0 | 1 | 0 | 22 | AT-122.15 |
| AT-123 | 16 | 0 | 0 | 1 | 0 | 17 | AT-123.2 |
| AT-15 | 6 | 0 | 0 | 0 | 0 | 6 | |
| AT-16 | 8 | 0 | 0 | 0 | 0 | 8 | |
| AT-18 | 2 | 0 | 0 | 0 | 0 | 2 | |
| AT-38 | 3 | 0 | 0 | 2 | 0 | 5 | AT-38.14, AT-38.15 |
| AT-41 | 6 | 0 | 0 | 1 | 0 | 7 | AT-41.17 |
| AT-70 | 10 | 0 | 0 | 0 | 0 | 10 | |
| AT-71 | 7 | 0 | 0 | 3 | 0 | 10 | AT-71.6, AT-71.8, AT-71.10 |
| AT-72 | 7 | 0 | 0 | 4 | 0 | 11 | AT-72.5, AT-72.9 to AT-72.11 |
| AT-73 | 2 | 0 | 0 | 4 | 0 | 6 | AT-73.1, AT-73.2, AT-73.4, AT-73.6 |
| AT-75 | 3 | 0 | 0 | 1 | 0 | 4 | AT-75.4 |
| AT-78 | 5 | 0 | 0 | 0 | 0 | 5 | |
| AT-79 | 0 | 0 | 0 | 7 | 0 | 7 | AT-79.1 to AT-79.7 |
| AT-80 | 6 | 0 | 0 | 0 | 0 | 6 | |
| AT-81 | 5 | 0 | 0 | 0 | 0 | 5 | |
| AT-82 | 1 | 0 | 0 | 6 | 0 | 7 | AT-82.1 to AT-82.5, AT-82.7 |
| AT-83 | 2 | 0 | 0 | 0 | 0 | 2 | |
| AT-84 | 8 | 0 | 0 | 7 | 0 | 15 | AT-84.4, AT-84.8 to AT-84.11, AT-84.13, AT-84.14 |
| AT-86 | 7 | 0 | 0 | 1 | 0 | 8 | AT-86.5 |
| AT-87 | 5 | 0 | 0 | 0 | 0 | 5 | |
| AT-92 | 12 | 0 | 0 | 0 | 0 | 12 | |
| AT-100 | 2 | 0 | 0 | 1 | 0 | 3 | AT-100.5 |
| AT-101 | 12 | 0 | 0 | 0 | 0 | 12 | |
| AT-104 | 6 | 0 | 0 | 4 | 0 | 10 | AT-104.4, AT-104.6, AT-104.7, AT-104.9 |
| AT-105 | 6 | 0 | 0 | 0 | 0 | 6 | |
| AT-106 | 8 | 0 | 0 | 4 | 0 | 12 | AT-106.21 to AT-106.24 |
| AT-107 | 10 | 0 | 0 | 1 | 0 | 11 | AT-107.17 |
| **Total** | **448** | **0** | **5** | **95** | **0** | **548** | |

16 parents have every Increment 3 case Pass: AT-06, AT-139, AT-54, AT-56, AT-15, AT-16, AT-18, AT-70, AT-78, AT-80, AT-81, AT-83, AT-87, AT-92, AT-101 and AT-105.

## 6. Measurements

### 6.1 AT-130 (RT-01, live update delivery)

- DEC-50.3 places the team board sample (AT-130.11) and the two-board sample (AT-130.13) in Increment 3. Spec 065 says that Increment 3 acceptance measures them.
- No measurement on main samples a team board paint or a change that affects two boards. `e2e/tests/measure/at130.spec.ts` subscribes to a team board, but its frames do not reach the page (catalogue open item 7).
- So this packet ran no AT-130 measurement. AT-130.11 and AT-130.13 are Gap (Q6).
- For information: the Increment 2 project board sample passed on a quiet host. Run `2570a4ac191e` on `c9395f6` gave a p95 of 618.7 ms of 200 changes with 0 misses (DEC-50.18, packet 098).

### 6.2 FIX-02 board reads and the `EXISTS` check (packet 112)

Packet 112 measured on a throwaway PostgreSQL 17.12 test container with FIX-02 at full size (seed 46), with `make measure-fields`.

| Series | Result | Target |
|---|---|---|
| 18 board read series, project and team boards, sorts, filters and deep pages | Pass. The highest p95 is 214.7 ms (project board, date range filter) | 95% within 2,000 ms (C, 04 section 5) |
| 10 clients at the same time, whole mix | Pass. p95 552.3 ms of 280 samples | The same |
| `EXISTS` check, all 50,000 task IDs | Pass. p95 114.4 ms | 1,000 ms send deadline (P) |
| `EXISTS` check, no readable ID | Pass. p95 137.5 ms | The same |

Packet 114 reran `make measure-fields`. The board reads and the `EXISTS` checks passed again.

### 6.3 CF-10 lock window (packets 112 and 114)

The CF-10 job holds the rows of the affected tasks from its lock step to its commit. An edit of an affected task waits for this window. The target is "at least 95% of ordinary task edits ... within one second" (C, 04 section 5, "Write response").

| Value, conversion of a field on 50,000 tasks | Packet 112 | Packet 114, before | Packet 114, after |
|---|---|---|---|
| Job time, start to commit | 7,958 ms | 7,964 ms | 6,309 ms |
| Lock step and mapping | 0.56 s | 0.59 s | 0.59 s |
| Value `UPDATE` | 4.06 s | 3.99 s | 4.18 s |
| Activity entries | 3.07 s | 3.12 s | 1.27 s |
| Longest edit probe wait | 7,376.5 ms | 7,348.6 ms | 5,715.4 ms |
| Result against 1,000 ms | Miss | Miss | Miss |

- Packet 114 wrote all activity entries with one statement. The job time fell by 1,655 ms (21%).
- Every edit probe sent before the commit still waited more than 1,000 ms. The probes start at fixed offsets, so they are not a 95% value.
- Packet 114 lists five proposals for David. Only batching (proposal 3) can reach 1,000 ms for 50,000 tasks. It needs a DEC, because CF-10 asks for all old or all new values.
- Proposal 5: accept the window for a rare administrator action, and show "Applying the change" on the task page too.
- The brief of this packet states that David accepted this wait for CF-10 on large fields on 2026-12-25. Packet 117 builds the task page state. No DEC in 07 records the acceptance yet (item N1).
- Answer (2026-12-25): DEC-55.8 records the acceptance as a deviation from the write response target. A C (DEC-55.8) note in 04, section 5, points to it.

## 7. Parts outside the Increment 3 cases

### 7.1 Parts that a later increment covers

Catalogue section 10 lists 38 parts of 23 parents that a later increment covers. They give no Increment 3 case, and this record does not count them. The deciding source of each part is the 06 index, a DEC or TEST-01. Q1 asks David to confirm the parts that only TEST-01 decides.

### 7.2 Increment 3 items without a parent test

Catalogue section 8 lists six items of the Increment 3 row and of DECs that no acceptance test names. Their packet tests ran as information. They do not count toward acceptance (Q2).

| Item | Tests on main | Result on `c702e18` |
|---|---|---|
| Status-change notification of the current eligible assignees | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` | Passed |
| Bulk assignee replacement | `api/tests/test_bulk_api.py::test_replacement_variants`, `test_replacement_notifies_new_assignee`, `test_bk02_replacement_denied` | Passed |
| Team retirement checklist | `api/tests/test_bulk_api.py::test_retirement_checklist`, `web/src/AdminRetireTeam.test.tsx` "dec41.1 the checklist moves the selected tasks to another team, repeats, then retires" | Passed |
| Handover support | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board`, `api/tests/test_inactive_owner_projects.py::test_on02_list_names_suspended_and_viewer_owners` | Passed |
| KX-07 usable position on Back to board | `web/src/BoardPosition.test.tsx` "KX-07 usable position: an anchor that left the board gives the stored offset" | Passed |
| The create form shows only the task fields that the creator can write | None | No test (catalogue open item 14) |

## 8. Gaps by proposed closing packet

The 95 gaps fall into five groups. Groups A to D are test-only packets, as packets 078 and 080 were for Increment 2. Group E needs a decision or a measurement tool first. Catalogue section 11 says what each gap misses.

| Group | Proposed closing packet | Cases | Count |
|---|---|---|---|
| A | Increment 3 gap tests, part A: API and access (pytest) | AT-08.6, AT-09.5, AT-10.1, AT-11.5, AT-95.13, AT-95.27, AT-38.14, AT-38.15, AT-41.17, AT-71.6, AT-71.8, AT-71.10, AT-72.5, AT-72.9, AT-72.10, AT-72.11, AT-73.1, AT-73.2, AT-73.4, AT-73.6, AT-75.4, AT-79.1 to AT-79.7, AT-82.1 to AT-82.4, AT-82.7 | 33 |
| B | Increment 3 gap tests, part B: field values, the CF-10 job and the audit (pytest, with the worker) | AT-55.23, AT-55.35, AT-57.10, AT-58.7, AT-58.8, AT-58.12, AT-58.13, AT-58.14, AT-59.5, AT-59.7, AT-60.4, AT-60.16, AT-60.17, AT-60.18, AT-60.20, AT-61.22, AT-99.15 to AT-99.19 | 21 |
| C | Increment 3 gap tests, part C: live team board (pytest live tests, Vitest and Playwright) | AT-62.24, AT-62.25, AT-62.29 to AT-62.35, AT-62.37, AT-64.15, AT-84.4, AT-84.8 to AT-84.11, AT-84.13, AT-86.5, AT-100.5, AT-104.4, AT-104.6, AT-104.7, AT-104.9, AT-107.17 | 24 |
| D | Increment 3 gap tests, part D: screens (Vitest and Playwright) | AT-04.10, AT-09.8, AT-29.11, AT-61.7, AT-82.5, AT-97.36, AT-97.41, AT-97.42, AT-122.15, AT-123.2 | 10 |
| E | A decision first, then a test or a measurement packet | AT-106.21 to AT-106.24 (Q3), AT-84.14 (Q7), AT-130.11 and AT-130.13 (Q6) | 7 |
| **Total** | | | **95** |

Notes on the groups:

- Group A needs a restricted source project for AT-82.1 to AT-82.4, for example "Private budget" with "Research pipeline" as the target (catalogue section 11).
- Group B: AT-58.12 to AT-58.14 need the job worker of packet 104 and a job that fails part way. AT-99.15 and AT-99.19 can only check absence, because main has no reminder feature and no built-in due date, priority or labels (catalogue open item 17).
- Group C: most cases repeat a project board test of Increment 2 on the team board.
- Group E: with answer A of Q3, the AT-106 cases join group A. With answer A of Q7, AT-84.14 joins group C. With answer A of Q6, a measurement packet adds the team board and two-board samples to the AT-130 tool, and AT-130.1 runs again.

## 9. Items for the approver

### 9.1 Questions of the catalogue (Q1 to Q7)

The catalogue, section 14, states these questions. This record repeats them, unchanged in meaning, with the state on `c702e18`.

- **Q1. Index entries that do not name a later or an earlier part.**
  - Facts: TEST-01 maps each child case to the first increment that delivers both its feature and its fixture data. The 06 index is the C source of the planned increment (06, section 5.2).
  - Facts: AT-31 shows "2 (final in 7)". DEC-47.7 places its comment journey in Increment 3.
  - Facts: AT-57, AT-58, AT-59, AT-60, AT-70, AT-71 and AT-123 show "3" only, but they have project, risk/issue, report, CSV or PDF parts. AT-97 and AT-99 do not name their report parts (catalogue section 10).
  - Options: A. a DEC revises these index entries, as DEC-50.3 and DEC-50.4 did. B. a DEC accepts the TEST-01 derivation of catalogue section 10.
  - Recommendation: A, because the index is the C source.
  - State on `c702e18`: the run counts the AT-31 comment journey as Increment 3 cases, as the catalogue does.
  - Answer (2026-12-25): DEC-55.1, option A. The 06 index entries of the ten tests name their later parts. The case states of this record do not change.
- **Q2. Increment 3 items without a parent test.**
  - Facts: the Increment 3 row says "Inactive ownership/assignment and bulk cases pass" and names status notifications. DEC-47.17 names the KX-07 usable position. No AT-nn names them.
  - Facts: feature acceptance counts child cases only (06, section 2.1). These items therefore do not count toward Increment 3 acceptance.
  - Options: A. a DEC adds parent tests for these items, and a later catalogue round derives their cases. B. a DEC accepts the packet tests of catalogue section 8 as their evidence, outside the catalogue.
  - Recommendation: A, because only child cases count toward acceptance.
  - State on `c702e18`: the packet tests of five items passed (section 7.2). The DEC-52.11 create form rule has no test.
  - Answer (2026-12-25): DEC-55.2, option A. 06, section 5.15, adds the parent tests AT-140 to AT-145. A later catalogue round derives their cases. The case states of this record do not change.
- **Q3. AT-106 owner transfer in the bulk team change.**
  - Facts: 03 names the owner transfer as one of the three revocations of every AT-106 write. The index places the bulk team change in Increment 3. Owner transfer comes in Increment 4 (DEC-52.9, AT-19).
  - Facts: the Increment 2 project-link tests run the owner transfer with SQL. The bulk tests of packet 087 do not run it.
  - Options: A. a test-only packet adds the owner transfer scenario with SQL, as the Increment 2 tests did. B. a DEC defers the owner transfer part with the four DEC-37.2 fields to Increment 4.
  - Recommendation: A, because the protected-write rule (AC-28) is the same, and the SQL setup exists.
  - State on `c702e18`: AT-106.21 to AT-106.24 are Gap.
  - Answer (2026-12-25): DEC-55.3, option A. Packet 120 adds the owner transfer scenario with SQL. The case states of this record do not change.
- **Q4. AT-107 trigger in Increment 3.**
  - Facts: 03 names a grant removal. DEC-45.15 places the grant removal in Increment 4 and the team board part in Increment 3. Main has no grant route.
  - Facts: the tests remove a team membership that carries the grant to the project.
  - Options: A. a DEC states that the membership removal is the Increment 3 trigger, and the grant removal stays in Increment 4. B. the team board part waits for the grant route in Increment 4.
  - Recommendation: A, because the client purge does not depend on the kind of revocation.
  - State on `c702e18`: 10 of the 11 AT-107 cases pass with the membership removal. AT-107.17 is Gap for another reason (group C).
  - Answer (2026-12-25): DEC-55.4, option A. The team membership removal is the Increment 3 trigger. The grant removal stays in Increment 4. The case states of this record do not change.
- **Q5. Fixture data of the Increment 3 cases.**
  - Facts: 06, sections 5.10, 5.13 and 5.14, say to use FIX-01 data. DEC-50.2 accepted the access and demo fixtures for the Increment 2 cases and says "FIX-01 comes before Increment 3".
  - Facts: packet 112 added the FIX-01 Increment 3 data. Most cited tests write their own rows on the access fixture.
  - Options: A. a DEC accepts the access fixture with the rows of each test for the Increment 3 cases. The FIX-01 data has its own tests. B. the acceptance run repeats the cases on the FIX-01 Increment 3 data.
  - Recommendation: A, because each test states its rows, and B needs new tests for every case.
  - State on `c702e18`: the 448 Pass cases rest on the rows of each test, not on the FIX-01 data. `api/tests/test_increment3_fixture.py` passed.
  - Answer (2026-12-25): DEC-55.5, option A. The access fixture with the rows of each test is accepted for the Increment 3 cases. The case states of this record do not change.
- **Q6. AT-130 team board and two-board samples.**
  - Facts: DEC-50.3 places these samples in Increment 3 but names no packet. No measurement on main samples them (catalogue open item 7).
  - Options: A. a measurement packet makes the AT-130 tool paint team board changes and two-board changes, and the acceptance run measures AT-130.1 again with them. B. a DEC defers the samples with the four DEC-37.2 fields.
  - Recommendation: A, because RT-01 is C for team boards.
  - State on `c702e18`: AT-130.11 and AT-130.13 are Gap. This packet ran no AT-130 measurement.
  - Answer (2026-12-25): DEC-55.6, option A. A later measurement packet adds the team board and two-board samples, and the acceptance run measures AT-130.1 again. The case states of this record do not change.
- **Q7. AT-84 comment case on a board.**
  - Facts: 03 says that the refetch of a granted watcher shows the comment change. A board card shows no comment, so the board shows no change.
  - Options: A. a DEC states that the column invalidation and the refetch are the board outcome, and the task page shows the comment. B. the card shows a comment count, which is a new feature.
  - Recommendation: A, because KX-02 lists the card content and names no comment count.
  - State on `c702e18`: AT-84.14 is Gap.
  - Answer (2026-12-25): DEC-55.7, option A. The column invalidation and the refetch are the board outcome, and the task page shows the comment. Packet 122 tests AT-84.14. The case states of this record do not change.

### 9.2 Other open items

The catalogue open items 1 to 8 are the questions above. The run gives this state for the items 9 to 32 and for new items N1 to N6.

| Item | State on `c702e18` | What the approver can do |
|---|---|---|
| 9. AT-106.16 and AT-106.20, "the next request is denied" | Both cases are Pass. After the grant removal the next bulk request gets `422` with the item reason `not_found`. After the downgrade it gets `403`. Nothing commits in either case | Confirm that both answers are a denial in the sense of 03 |
| 10. "Within about 1 second" | The live pytest tests use a 2-second bound (`RT01_SECONDS`). They check the delivery. AT-130 is the time measure, and it is Gap for team boards (Q6) | Information |
| 11. AT-29 and AT-105, the hidden comment in the link preview | AT-29.3 and AT-29.6 are Pass. The preview gives an administrator the hidden comment without its body. The discussion route gives the retained body | Confirm that the discussion route meets the administrator part of AT-29 |
| 12. AT-87 placeholder and removal | AT-87.1 to AT-87.5 are Pass under DEC-29: the event names only the task, and the placeholder comes from the refetch | Information |
| 13. AT-64 polling fallback, reconnect and duplicate bullets | No comment case. The Increment 2 catalogue tested them with an assignment notification | Information |
| 14. DEC-52.11 create form rule | No test names it. No case | Part of Q2 |
| 15. AT-58, "every other type change" | AT-58.5 and AT-58.6 are Pass. The test samples 8 type pairs against the allow list of the server | Confirm that the sample proves "every other type change" |
| 16. AT-54 bullet 5, `record_type_not_available` | Pass in Increment 3. Increment 4 tests the CF-02 rule again | Information |
| 17. AT-99 absence cases | AT-99.15 and AT-99.19 are Gap. They can only check absence | Part of group B |
| 18. AT-123 combined `PATCH` with `custom_values` | The P cases of spec 065 are Pass | Information |
| 19. AT-72 search cases | AT-72.10 and AT-72.11 are Gap | Part of group A |
| 20. AT-78 proves the disclosure revision only | AT-78.1 to AT-78.5 are Pass. The export downloads come in Increment 6 | Information |
| 21. AT-80 and AT-81 "deactivated" read as suspended | AT-80 and AT-81 are Pass with the suspended state (spec 094, P) | Confirm the reading |
| 22. AT-86.10, the recipient limit on the new team board topic | AT-86.10 is Pass. AT-86.5 is Gap: only the outbox test covers an operational task | Information |
| 23. AT-97 custom field cases rest on the Increment 2 mechanism | The custom field cases pass. AT-97.36 is Gap | Information |
| 24. AT-97 and CF-15, a suspended person in the person sort | The test counts the display name | Confirm the rule, or ask for a DEC |
| 25. AT-61, the `422` and the notice for filters that 06 says "must not offer" | The cases pass with the answers of main. 06 states neither answer | Confirm the answers |
| 26. Test-plan mappings of packets 081 and 086 that do not match 03 | The run follows the catalogue. The cases are Gap | Part of groups A and C |
| 27. `test_viewer_team_exposure.py` cites a viewer test that does not exist | AT-38.14 and AT-38.15 are Gap | Part of group A |
| 28. Vitest titles renamed by packets 079 and 081 | Every cited title is on `c702e18` | Closed for this run |
| 29. One test for sorted drag and Move to | AT-139.11, AT-139.13 and AT-139.15 are Pass | Information |
| 30. Playwright cases need the `E2E` run (DEC-47.11) | The run record, section 2, gives the `E2E` run state | Item N2 |
| 31. Evidence cited at `db2de8c` | Packets 114 and 116 changed tests. Only AT-60.8 changed state (run record, section 6) | Closed for this run |
| 32. AT-11, which project total | AT-11.2 (board column total) is Pass. AT-11.5 (project list count) is Gap | Say which total 06 means. Group A closes AT-11.5 in either case |
| N1. CF-10 lock window on large fields | Miss against 1,000 ms (section 6.3). The brief of this packet states that David accepted the wait on 2026-12-25. No DEC records it | Record the acceptance in a DEC, because the write target of 04, section 5, is C. Name the field size and the task page state of packet 117. Answer (2026-12-25): DEC-55.8 records the acceptance |
| N2. `CI` run 51808712030 and `E2E` run 51808712067 on `c702e18` | `E2E` run 51808712067: success. `CI` run 51808712030: failure. Its annotation names `web/src/CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector" (packet 105). The test asserts the focus on the column selector after a Move to. It failed in 3 of 13 local runs alone, with the same assertion. No case cites it. Two other Vitest tests failed once each in a local `make test` and passed alone: `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" and `web/src/DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed" | A required check is red on `c702e18`. We recommend a small test fix packet for the three flaky tests, then a new `CI` run. The case states of this record do not depend on the three tests |
| N3. Packet 117 is not on the acceptance commit | Section 1.3 | Rerun the cited tests of AT-54, AT-57 and AT-58 after it merges |
| N4. Increment 2 acceptance | No DEC records Increment 2 acceptance. The parents with an Increment 2 part have no final verdict (TEST-01) | Decide Increment 2 first, as `docs/reviews/increment-2-acceptance.md`, section 10, asks |
| N5. The catalogue header | The header still says "Every case is Not run". Spec 115 does not allow a later packet to edit the catalogue, so packet 118 left it unchanged | Allow a one-line pointer to the run record in a later docs packet, or leave it |
| N6. Manual sessions | AT-31.10 to AT-31.13 and AT-31.17 wait for the sessions of `docs/reviews/increment-3-manual-sessions.md`. S5 needs NVDA | Run the sessions. A later docs packet copies the results |

## 10. What blocks the feature acceptance rule

### 10.1 On `c702e18` (first run)

100 of the 548 cases are not Pass on `c702e18`:

| Group | Cases | State | Next step |
|---|---|---|---|
| Manual sessions | 5 | Manual pending | David runs S1 to S5 (item N6) |
| Gap groups A to D | 88 | Gap | Four test-only packets (section 8) |
| Gap group E | 7 | Gap | Answers to Q3, Q6 and Q7, then a test or a measurement packet |

No case fails. After these steps, a short rerun on a new acceptance commit gives the states for the decision of David. Other open points:

- Increment 2 acceptance (item N4) and the CF-10 wait (item N1) need a DEC.
- The `CI` run on `c702e18` is red because of a flaky Vitest test (item N2). A new acceptance commit needs a green `CI` run.

### 10.2 On `ac06552` (rerun, packet 141)

Section 11 gives the rerun. 63 of the 671 cases are not Pass on `ac06552`:

| Group | Cases | State | Next step |
|---|---|---|---|
| Cases that cite a Playwright test | 61 | `E2E` evidence open | David reads the failed test of `E2E` run 52363998527, or starts the workflow again (section 11.8, item 1) |
| AT-130.11 and AT-130.13 | 2 | Gap | A quiet-host run of `make measure-at130` on the acceptance commit, or a DEC that accepts the shared-host run `5f11366f10ce` (section 11.8, item 2) |

No local run failed, and no case is Fail. The gap groups A to E of section 8 are closed. Item N6 is closed (packet 140).

What still blocks the feature acceptance rule:

- The `E2E` evidence of the 61 Playwright cases (DEC-47.11).
- The quiet-host AT-130 run for AT-130.11 and AT-130.13, or a decision on them.

Other open points:

- The seven readings behind 18 Pass cases (section 11.8, item 3). They change no state unless David reads a rule differently.
- The `CI` run on `ac06552` is green (section 11.8, item 4).
- Items N1 and N4 are closed by DEC-55.8 and DEC-57.5.
- After these steps, David decides on Increment 3 acceptance. A later DEC packet records it.

## 11. Rerun on `ac06552`

Packet 141 (`docs/specs/141-i3-acceptance-rerun.md`) added this section on 2026-12-28. Sections 1 to 10 give the first run, on `c702e18`. Their text stays. This section decides nothing. Acceptance is the decision of David. A later DEC packet records it.

### 11.1 Commit, scope and runs

- The acceptance commit of the rerun is `ac06552`, the merge of PR #204 (packet 140).
- Packets 117 to 140 merged after `c702e18`, in PRs #181 to #204. They closed the gaps of section 8, recorded DEC-55 to DEC-59 and added the parents AT-140 to AT-145.
- The catalogue now holds 671 child cases of 57 parents. Section 8 of the catalogue holds the 123 cases of AT-140 to AT-145.
- Section 10 of `docs/reviews/increment-3-catalogue-run.md` gives each run, the counts and every case that changed. In short:

| Run | Result on `ac06552` |
|---|---|
| `UV_NO_SYNC=1 make test` | pytest 5,474 passed, 0 failed, in 26.2 minutes. Vitest 1,584 passed, 0 failed, in 81 files. The production build and the no-eval check passed |
| `flock /dev/shm/pm-e2e.lock make e2e-dev` | 143 passed, 0 failed, in 13.4 minutes. Cleanup complete |
| Manual sessions S1 to S5 | Pass, run by David Tidey on 2026-12-28 on `733ab54`. No file under `api`, `web`, `e2e` or `tests` changes between `733ab54` and `ac06552` |
| `CI` run 52363998563 | Success. Job `test` completed at 19:29:11 UTC |
| `E2E` run 52363998527 | Failure. The step "Browser smoke test" ended with exit code 2 at 19:19:09 UTC. The job log needs a sign-in, so the failed test is not known |
| `make measure-at130`, shared host | Run `5f11366f10ce`, evidence only. Valid sample of 400 changes, no problem, whole sample p95 781.5 ms, pass. Not a quiet-host run |

### 11.2 Entry conditions and replacement gates

The entry conditions of 06, section 2.2, do not change. The table of section 3.1 stays: each condition is Met. OI-12 and OI-13 stay open. They are not acceptance cases.

| Finding (DEC-45.15) | Cases | State on `c702e18` | State on `ac06552` |
|---|---|---|---|
| R-001 (DEC-37.13), AT-100 | AT-100.4 to AT-100.6 | 2 Pass, 1 Gap | 3 Pass |
| R-002 and N-005 (DEC-37.12), AT-101 | AT-101.1 to AT-101.12 | 12 Pass | 6 Pass, 6 `E2E` evidence open |
| R-005 (DEC-37.12), AT-104 and AT-92 | AT-104.1 to AT-104.10, AT-92.14 to AT-92.25 | AT-104: 6 Pass, 4 Gap. AT-92: 12 Pass | AT-104: 10 Pass. AT-92: 12 Pass |
| R-014 (DEC-37.11, DEC-55.4), AT-107 | AT-107.10 to AT-107.20 | 10 Pass, 1 Gap | 7 Pass, 4 `E2E` evidence open |
| N-002 (DEC-37.13), AT-106 | AT-106.13 to AT-106.24 | 8 Pass, 4 Gap | 12 Pass |

### 11.3 Feature acceptance rule

06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14): "An increment is accepted when every atomic child case mapped to it passes."

A Playwright case cites the local `make e2e-dev` run and the `E2E` run on the acceptance commit (DEC-47.11). Every cited Playwright test passed in the local run, but the `E2E` run failed with an unknown test. The five state values have no value for this. So the run record adds one value, "`E2E` evidence open" (its section 10.4). This record does not guess.

| State | Child cases on `ac06552` | On `c702e18` (section 3.3) |
|---|---|---|
| Pass | 608 | 448 |
| Fail | 0 | 0 |
| Manual pending | 0 | 5 |
| Gap | 2 | 95 |
| Deferred | 0 | 0 |
| `E2E` evidence open | 61 | Not used |
| **Total** | **671** | **548** |

- 666 cases cite a test on main. Every cited test passed in the local runs.
- The 5 manual cases are Pass (packet 140).
- 61 cases cite a Playwright test. Their state waits for the failed test of `E2E` run 52363998527. If that test is not cited, the 61 cases are Pass. If it is cited, its cases are Fail until a run shows the cause.
- AT-130.11 and AT-130.13 are Gap. Their evidence is the quiet-host run of `make measure-at130`, and no such run took place on `ac06552` (section 11.6).
- No case is Deferred. No local run failed.
- 18 Pass cases rest on a reading that David has not confirmed yet (section 11.7). They stay Pass unless David reads the rule differently.

The rule is not met on `ac06552`. 63 of the 671 cases are not Pass: 61 wait for the `E2E` evidence, and 2 are Gap. If the 61 cases are Pass, only AT-130.11 and AT-130.13 block the rule.

TEST-01 also says that a parent passes only when every child case of every increment passes. DEC-57.5 accepted Increment 2 on 2026-12-26 (item N4). The parts of Increments 4 to 7 (catalogue section 10) still have no verdict. So no parent with a later part has a final verdict.

### 11.4 Increment 3 deliverables

Every deliverable of section 4 has its feature on `ac06552`, and every cited test passed in the local runs. The status "Built, cases open" now has only two causes: the `E2E` evidence of the Playwright cases, and the AT-130 samples. The packet numbers name the packets after `c702e18`.

| Deliverable (06 text) | Status on `ac06552` | Packets after `c702e18` | Cases on `ac06552` |
|---|---|---|---|
| Mixed team boards | Built, cases open (`E2E`) | 122, 123 | AT-04: 8 Pass of 10, 2 `E2E` open. AT-06: 4 of 4. AT-62 team board part: 12 Pass of 17, 5 `E2E` open |
| Comments | Built | 120, 123, 140 | AT-08: 15 of 15. AT-29: 11 of 11. AT-31 comment journey: 8 of 8 |
| Comment/status notification completion | Built, cases open (`E2E`) | 122, 135 | AT-64 comment part: 1 Pass of 3, 2 `E2E` open. AT-140: 8 of 8 |
| Task-change history | Built | 121, 137 | AT-60: 20 of 20 |
| Approved bulk actions | Built, cases open (`E2E`) | 120, 135 | AT-106 bulk team change: 12 of 12. AT-141: 51 Pass of 52, 1 `E2E` open |
| Owner/assignee handover support | Built, cases open (`E2E`) | 135 | AT-143: 19 of 19. AT-142 (team retirement checklist): 17 Pass of 18, 1 `E2E` open |
| Custom field definitions and values for both tiers on tasks, nine types | Built, cases open (`E2E`) | 117, 120, 121, 135 | AT-54: 9 Pass of 11, 2 `E2E` open. AT-55: 43 Pass of 44, 1 `E2E` open. AT-56: 10 Pass of 13, 3 `E2E` open. AT-70: 10 of 10. AT-71: 10 of 10. AT-73: 6 of 6. AT-145: 11 Pass of 13, 2 `E2E` open |
| Administration screens for field definitions | Built, cases open (`E2E`) | 117 | The screen cases of AT-54, AT-57 and AT-59. AT-57: 12 Pass of 13, 1 `E2E` open |
| The durable job worker runs select-option removal mapping (CF-10) | Built | 117, 121 | AT-58: 16 of 16. Packet 117 shows the change state on the task page (DEC-55.8) |
| One shared task operates across boards without duplicate counts | Built, cases open (`E2E`) | 120, 123 | AT-09: 4 Pass of 8, 4 `E2E` open. AT-11: 5 of 5 |
| Selected notifications respect current access | Built | none | AT-29.4 and AT-64.16 Pass |
| Inactive ownership/assignment and bulk cases pass | Built | 120, 135 | AT-80: 6 of 6. AT-81: 5 of 5. AT-106: 12 of 12. AT-143: 19 of 19 |
| Custom field validation, retire/restore, type change, limit, activity, board filter and promotion cases pass for tasks (AT-54 to AT-61) | Built, cases open (`E2E`) | 117, 121, 123 | AT-54 to AT-61: 136 Pass of 146, 10 `E2E` open |
| Board Sort by on custom fields (KX-11, CF-15), AT-97 and AT-99 | Built, cases open (`E2E`) | 121, 123 | AT-97: 26 Pass of 29, 3 `E2E` open. AT-99: 19 of 19 |
| Person-field cardinality and the person picker (CF-16), AT-122 | Built, cases open (`E2E`) | 123 | AT-122: 21 Pass of 22, 1 `E2E` open |
| Custom values on a project move (CF-17), AT-123 | Built | 120, 123 | AT-123: 17 of 17. AT-82: 7 of 7 |
| Option removal mapping in one transaction (CF-10) | Built | 121 | AT-58.13 and AT-58.14 are Pass |
| The team-board parts of AT-95 and AT-139 pass | Built, cases open (`E2E`) | 120 | AT-95: 15 Pass of 18, 3 `E2E` open. AT-139: 8 Pass of 10, 2 `E2E` open |

Other Increment 3 items of section 4:

- KX-07 usable position (DEC-47.17, DEC-52.15): AT-144 is its parent (DEC-55.2). 8 Pass of 13, 5 `E2E` open.
- The create form shows only the task fields that the creator can write (DEC-52.11): AT-145 is its parent. AT-145.8 is Pass. It rests on the reading of "can write" that David Tidey confirmed on 2026-12-27.
- AT-130 team board and two-board samples (DEC-50.3): Gap (section 11.6).

### 11.5 Parent tests

Section 10.6 of `docs/reviews/increment-3-catalogue-run.md` gives the counts of each of the 57 parents.

- 32 parents have every Increment 3 case Pass.
- 24 parents have only Pass cases and cases with the `E2E` evidence open.
- AT-130 has 2 Gap cases.

On `c702e18`, 16 of 51 parents had every Increment 3 case Pass (section 5).

### 11.6 Measurements

AT-130 (RT-01, live update delivery):

- DEC-55.6 answers Q6 with option A. Packet 126 made the AT-130 tool paint team board changes and two-board changes. The catalogue cites the tool for AT-130.11 and AT-130.13.
- Catalogue open item 7: David Tidey confirmed on 2026-12-27 that both cases take their result from the quiet-host run of the acceptance run.
- Packet 126 ran the tool once on the shared host (run `7c473403e852`, on its branch, evidence only). 400 of 400 changes were in the sample, with 0 misses. The whole sample p95 was 1,490.2 ms.
- That run had one problem: a two-board delayed-response change painted 86.9 ms after its acknowledgement. So the run has no verdict. Packet 126 says that a fix packet as packet 091 is the next step if the quiet-host run repeats this.
- No quiet-host run took place on `ac06552`. Other jobs ran on the host during packet 141.
- Packet 141 ran the tool once on the shared host on `ac06552`, after its other runs. Run `5f11366f10ce` is evidence only. The load average was 5.0 at the start and 2.3 at the end.
  - The sample is valid: 400 of 400 changes, 0 misses, and the runner reported no problem.
  - The sample holds 70 team board moves and 30 team board reorders (AT-130.11), and 100 two-board moves (AT-130.13).
  - The whole sample p95 is 781.5 ms, against the 1,000 ms limit, so the run gives a pass.
  - The delayed-response problem of packet 126 did not occur.
  - Section 10.7 of `docs/reviews/increment-3-catalogue-run.md` gives the numbers of each kind.
- The Increment 2 sample: DEC-57.3 accepted run `2570a4ac191e` on `c9395f6` as the AT-130.1 evidence of Increment 2.

FIX-02 board reads and the `EXISTS` check (section 6.2): no later packet changed them.

CF-10 lock window (section 6.3):

- DEC-55.8 records the acceptance of the edit wait on large fields as a deviation from the write response target. A C (DEC-55.8) note in 04, section 5, points to it. Item N1 is closed.
- Packet 117 shows "Waiting for the worker" or "Applying the change" next to the value on the task page. The field list reads again until the change ends. The cited tests of AT-54, AT-57 and AT-58 pass in the local runs on `ac06552` (item N3).
- No later packet measured the lock window again.

### 11.7 Questions and open items

Questions Q1 to Q7 (section 9.1):

| Question | State on `ac06552` |
|---|---|
| Q1. Index entries of the later parts | Answered. DEC-55.1, option A. The 06 index names the later parts |
| Q2. Increment 3 items without a parent test | Answered. DEC-55.2, option A. AT-140 to AT-145 have 123 cases: 114 Pass and 9 with the `E2E` evidence open |
| Q3. AT-106 owner transfer | Answered. DEC-55.3, option A. Packet 120 added the scenario with SQL. AT-106.21 to AT-106.24 are Pass |
| Q4. AT-107 trigger | Answered. DEC-55.4, option A. AT-107: 7 Pass of 11, 4 `E2E` open |
| Q5. Fixture data | Answered. DEC-55.5, option A. `api/tests/test_increment3_fixture.py` passes |
| Q6. AT-130 samples | Answered. DEC-55.6, option A. Packet 126 built the tool. The quiet-host run is still open (section 11.6) |
| Q7. AT-84 comment case on a board | Answered. DEC-55.7, option A. AT-84.14 is Pass |

Open items 9 to 32 and N1 to N6 (section 9.2):

| Item | State on `ac06552` |
|---|---|
| 9. AT-106.16 and AT-106.20, "the next request is denied" | Open. Both cases are Pass. David has not confirmed that the `422` with `not_found` and the `403` are a denial in the sense of 03 (DEC-55, "Not changed"). Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 10. "Within about 1 second" | Closed. David Tidey confirmed the 2-second bound of `RT01_SECONDS` for AT-84.9 to AT-84.11 on 2026-12-27 (packet 137) |
| 11. AT-29 and AT-105, the hidden comment in the link preview | Open. AT-29.3 and AT-29.6 are Pass. David has not confirmed the reading. Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 12. AT-87 placeholder and removal | Information. AT-87.1 to AT-87.3 and AT-87.5 are Pass under DEC-29. AT-87.4 has the `E2E` evidence open |
| 13. AT-64 polling fallback, reconnect and duplicate bullets | Information. No comment case |
| 14. DEC-52.11 create form rule | Closed. AT-145.8 is Pass. David Tidey confirmed the reading of "can write" on 2026-12-27 |
| 15. AT-58, "every other type change" | Open. AT-58.5 and AT-58.6 are Pass. David has not confirmed that the sample of 8 type pairs proves "every". Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 16. AT-54 bullet 5, `record_type_not_available` | Information. Increment 4 tests the CF-02 rule again |
| 17. AT-99 absence cases | Closed. AT-99.15 to AT-99.19 are Pass (packet 121). They check absence |
| 18. AT-123 combined `PATCH` | Information. The P cases are Pass |
| 19. AT-72 search cases | Closed. AT-72.10 and AT-72.11 are Pass (packet 120) |
| 20. AT-78 proves the disclosure revision only | Information. The export downloads come in Increment 6 |
| 21. AT-80 and AT-81 "deactivated" read as suspended | Open. The cases are Pass. David has not confirmed the reading of spec 094 (P). Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 22. AT-86.10 and an operational task departure | Closed. AT-86.5 is Pass (packet 122) |
| 23. AT-97 custom field cases rest on the Increment 2 mechanism | Closed. AT-97.36 is Pass (packet 123) |
| 24. AT-97 and CF-15, a suspended person in the person sort | Open. AT-97.25 and AT-97.26 are Pass. The test counts the display name. Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 25. AT-61, the `422` and the notice | Open. AT-61.5, AT-61.10 and AT-61.21 are Pass with the answers of main. Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| 26. Test-plan mappings that do not match 03 | Closed. Packets 120 and 122 added tests with the setup of 03 |
| 27. A viewer test that did not exist | Closed. Packet 120 added the viewer tests. AT-38.14 and AT-38.15 are Pass |
| 28. Renamed Vitest titles | Closed. Every cited title is on `ac06552` |
| 29. One test for sorted drag and Move to | Information. AT-139.11, AT-139.13 and AT-139.15 are Pass |
| 30. Playwright cases need the `E2E` run (DEC-47.11) | Open. `E2E` run 52363998527 on `ac06552` failed. 61 cases wait for its failed test (section 11.8, item 1). Closed by DEC-60.1 (2026-12-28). Section 12 gives the answer |
| 31. Evidence cited at `db2de8c` | Closed. Packets 136 and 137 cite the tests on main. Every citation is on `ac06552` |
| 32. AT-11, which project total | Open. AT-11.2 (board column total) and AT-11.5 (project list count) are Pass. David has not said which total 06 means. Closed by DEC-60.3 (2026-12-28). Section 12 gives the answer |
| N1. CF-10 lock window | Closed. DEC-55.8 |
| N2. `CI` run on `c702e18` red | Closed for `CI`. Packet 119 removed the races of the flaky Vitest tests. `CI` run 52363998563 on `ac06552` completed with success. The `E2E` run is item 30 |
| N3. Packet 117 not on the acceptance commit | Closed. Packet 117 is on `ac06552`. The cited tests of AT-54, AT-57 and AT-58 pass in the local runs |
| N4. Increment 2 acceptance | Closed. DEC-57.5 accepted Increment 2 on 2026-12-26 |
| N5. The catalogue header | Open. The status line still says "Every case is Not run". The revision line names packets 127 to 137. Closed by DEC-60.5 (2026-12-28). Section 12 gives the answer |
| N6. Manual sessions | Closed. Packet 140 recorded S1 to S5, all Pass |

The catalogue open items 33 to 42 are closed (catalogue section 13). DEC-56, DEC-58, DEC-59, the confirmations of David Tidey of 2026-12-27 and packets 130 to 138 close them.

### 11.8 Items for the approver

1. **The `E2E` run on `ac06552` failed with an unknown test.**
   - Facts: `E2E` run 52363998527 failed in its step "Browser smoke test" with exit code 2. Its log and its artifact `e2e-failure-52363998527-1` need a sign-in. So this packet did not read the failed test.
   - Facts: the local `make e2e-dev` run on `ac06552` passed all 143 tests. The `E2E` run 52179645385 on `733ab54` completed with success. Between `733ab54` and `ac06552`, only the 7 Markdown files of packet 140 change.
   - Facts: 61 cases cite a Playwright test (section 11.3). DEC-47.11 makes a recorded `E2E` run on the acceptance commit their evidence.
   - Options: A. David reads the failed test in the job log, for example with `gh run view 52363998527 --log-failed`. If no case cites it, the 61 cases are Pass. If a case cites it, that case is Fail, and a docs packet records the cause after a rerun. B. David starts the `E2E` workflow again on `ac06552` and gives the new run ID. A green run is the evidence. C. A DEC accepts `E2E` run 52179645385 on `733ab54` as the evidence, because the code and the tests are the same.
   - Recommendation: A, then B if the failed test is cited or the log shows a fault of the runner. A keeps the evidence on the acceptance commit, as DEC-47.11 asks.
2. **AT-130.11 and AT-130.13 need the quiet-host AT-130 run.**
   - Facts: section 11.6. The tool of packet 126 is on main. Its unit tests pass. No quiet-host run took place on `ac06552`.
   - Facts: the expected outcome of both cases is the content of the sample: team board changes (AT-130.11) and changes that affect two boards (AT-130.13). DEC-55.6 also asks that the run measures AT-130.1 again with them.
   - Facts: the shared-host run `5f11366f10ce` on `ac06552` has a valid sample. It holds 100 team board changes and 100 two-board changes. Its whole sample p95 is 781.5 ms, a pass, under a load average of 2.3 to 5.0.
   - Options: A. Hermes runs `make measure-at130` on `ac06552` on a quiet host, with no other job, and a docs packet records it. B. A DEC accepts run `5f11366f10ce` as the evidence of AT-130.11 and AT-130.13. C. A DEC defers both cases with the four DEC-37.2 fields.
   - Recommendation: B. The run is valid and complete, it has the change kinds of both cases, and it passes under load. A quiet-host run measures the same code. Choose A if David keeps the quiet-host rule of 2026-12-27.
3. **Seven readings behind 18 Pass cases.**
   - Facts: items 9, 11, 15, 21, 24, 25 and 32 of section 9.2. Their 18 cases are Pass with the reading that the record states. DEC-55 lists these items as not answered.
   - Options: A. David confirms each reading, and the cases stay Pass. B. David reads one rule differently. Its cases then change to Gap, and a test or code packet follows.
   - Recommendation: A for each item. Each reading follows the answer of main and the C text. Section 9.2 gives the facts.
4. **`CI` run 52363998563 on `ac06552`.**
   - Facts: completed with success.
   - Recommendation: David confirms the result, as DEC-57.4 did for `9a86c0d`.
5. **The catalogue header (item N5).**
   - Options: A. The DEC packet that records the acceptance adds a one-line pointer to the run record. B. The header stays as it is.
   - Recommendation: A, because a reader of the catalogue sees "Not run" today.
6. **The acceptance decision.**
   - After items 1 to 4, every Increment 3 case has a state for the decision of David under 06, section 2.1.
   - A later DEC packet records the decision. This record decides nothing.

## 12. Approver answers and acceptance (DEC-60)

DEC-60 (07-decision-register, section 5.39) records the answers of David Tidey of 2026-12-28. This section gives them. Sections 10 and 11 keep the run results on `ac06552`. (added 2026-12-28, DEC-60)

### 12.1 Answers to the items of section 11.8

1. **The `E2E` run on `ac06552` failed with an unknown test.**
   - Answer (2026-12-28, DEC-60.1): the rerun on the acceptance commit.
   - Attempt 1 of `E2E` run 52363998527 on `ac06552` failed 2 of 143 tests in its step "Browser smoke test".
   - The failed tests are `e2e/tests/live-notifications.spec.ts:161` (AT-64.1, AT-64.2) and `e2e/tests/manual-m4-live.spec.ts:34` (AT-31.7, AT-136.9).
   - Each test waited 20 s for a live change that did not arrive. Each also failed once alone in `E2E` runs 51977785300 and 51965119581 (2026-12-26), and passed in later runs.
   - No Increment 3 case cites either test.
   - Attempt 2 of the same run on `ac06552` completed with success on 2026-12-28 at 21:26 UTC. Attempt 2 is the `E2E` evidence under DEC-47.11.
   - So the 61 cases with the `E2E` evidence open are Pass.
   - The two tests are an open follow-up (section 12.4). They are not a defect of a case.

2. **AT-130.11 and AT-130.13 need the quiet-host AT-130 run.**
   - Answer (2026-12-28, DEC-60.2): accept the shared-host run (this is option B of section 11.8, item 2).
   - David Tidey accepts AT-130 run `5f11366f10ce` on `ac06552` as the evidence of AT-130.11 and AT-130.13. It is also the evidence of AT-130.1 again (DEC-55.6).
   - The sample holds 100 team board changes: 70 moves and 30 reorders (AT-130.11). It also holds 100 two-board changes (AT-130.13).
   - The whole sample p95 is 781.5 ms, a pass, under a load average of 2.3 to 5.0. Section 11.6 gives the values.
   - No quiet-host run follows. AT-130.11 and AT-130.13 are Pass.

3. **Seven readings behind 18 Pass cases.**
   - Answer (2026-12-28, DEC-60.3): confirmed (this is option A of section 11.8, item 3). David Tidey confirms the readings of items 9, 11, 15, 21, 24, 25 and 32 of section 9.2 as this record states them.
   - For item 32, both totals of AT-11 are what 06 means: the board column total (AT-11.2) and the project list count (AT-11.5).
   - The 18 cases of section 3.3 stay Pass.

4. **`CI` run 52363998563 on `ac06552`.**
   - Answer (2026-12-28, DEC-60.4): confirmed. David Tidey confirms `CI` run 52363998563 on `ac06552`, Success.
   - DEC-57.4 did the same for `9a86c0d`.

5. **The catalogue header (item N5).**
   - Answer (2026-12-28, DEC-60.5): add a pointer (this is option A of section 11.8, item 5).
   - The status line of `docs/acceptance/increment-3-catalogue.md` now points to the run record and to this record, with the revision mark "(revised 2026-12-28, DEC-60.5)".
   - Nothing else in the catalogue changes.

### 12.2 Increment 3 acceptance

Answer (2026-12-28, DEC-60.6): accepted. David Tidey accepts Increment 3 on 2026-12-28 under 06, section 2.1, "Feature acceptance" (TEST-01).

- The acceptance commit is `ac06552`.
- The evidence is the rerun of packet 141 (sections 10 and 11), the manual sessions of packet 140 and the answers DEC-60.1 to DEC-60.4.
- With DEC-60.1 and DEC-60.2, every one of the 671 Increment 3 cases is Pass. No case is Deferred.
- The parts of the parent tests in Increments 4 to 7 still have no verdict (TEST-01).
- The open points of section 10.2 are closed.

### 12.3 Counts after DEC-60

A script counted the case states of the run record, sections 9, 10.8 and 10.9. Then it applied DEC-60.1 and DEC-60.2.

| State | Child cases after DEC-60 | On `ac06552` (section 11.3) |
|---|---|---|
| Pass | 671 | 608 |
| Fail | 0 | 0 |
| Manual pending | 0 | 0 |
| Gap | 0 | 2 |
| Deferred | 0 | 0 |
| `E2E` evidence open | 0 | 61 |
| **Total** | **671** | **671** |

- The 61 cases with the `E2E` evidence open change to Pass (DEC-60.1).
- AT-130.11 and AT-130.13 change from Gap to Pass (DEC-60.2).
- The 18 Pass cases that rest on the seven readings stay Pass (DEC-60.3).

Status of the Increment 3 parts of the 57 parent tests:

| Status | Count after DEC-60 | Count on `ac06552` (section 11.5) | Tests that changed |
|---|---|---|---|
| Every Increment 3 case Pass | 57 | 32 | The 24 parents with the `E2E` evidence open (DEC-60.1) and AT-130 (DEC-60.2) |
| Only Pass and `E2E` evidence open | 0 | 24 | |
| A Gap case | 0 | 1 | |
| A Fail case | 0 | 0 | |
| **Total** | **57** | **57** | |

The feature acceptance rule is met on `ac06552`. A parent passes only when its cases of every increment pass (TEST-01). The parts of Increments 4 to 7 (catalogue section 10) have no verdict yet.

### 12.4 Open follow-ups

- The tests `e2e/tests/live-notifications.spec.ts:161` and `e2e/tests/manual-m4-live.spec.ts:34`: a live-update flake on the GitHub runner (DEC-60.1). A later packet fixes the two tests.
- OI-12 and OI-13 stay open. They are not acceptance cases.
- The items of section 11.7 with the state "Information" do not change.
