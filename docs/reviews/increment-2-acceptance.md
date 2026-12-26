# Increment 2 acceptance check and GATE-I2 review record

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-acceptance.md` |
| **Date** | 2026-12-24 (first version 2026-12-11, second version 2026-12-17). Rerun 2026-12-26 (packet 128) |
| **Acceptance commit** | `66f6ed9` (merge of PR #160, packet 097). Second version: `9f15750`. Rerun of the open cases: `9a86c0d` (merge of PR #188), section 11 |
| **Status** | Evidence for the approver. This record decides nothing. David Tidey accepted Increment 2 on 2026-12-26 (DEC-57.5). Section 12 gives the answers (revised 2026-12-26, DEC-57) |
| **Approver** | David Tidey (DEC-37.1) |
| **Run record** | `docs/reviews/increment-2-catalogue-run.md` (packets 060, 098 and 128) |

## 1. Purpose, scope and status

David Tidey asked for the Increment 2 acceptance check and the GATE-I2 review on 2026-12-11. The first version of this record described main at `6d66c84`. DEC-47 answered its 15 items. Packet 060 updated the record to `9f15750` (2026-12-17). DEC-50 answered its 15 items.

Packet 098 updates the record to the new acceptance commit `66f6ed9` (2026-12-24). Every row of "Work before Increment 2 acceptance (DEC-50.21)" merged or ran.

- It shows the state of GATE-I2 and GATE-I2.P.
- It shows the state of each approved deferral that is due at Increment 2 acceptance.
- It shows the state of each Increment 2 deliverable and of each acceptance test with an Increment 2 part.
- It marks each gap of the earlier versions as closed, open or moved.
- It lists the current items for the approver, and section 10 gives the decision that is open.

Packet 128 reruns the 9 open cases of section 10 on the new acceptance commit `9a86c0d` (2026-12-26), as section 10.5, step 4, asks. Section 11 gives the result. Sections 1 to 9 keep the state on `66f6ed9`. Notes in sections 3.3, 8.3 and 10 point to section 11.

Packet 131 adds section 12 (2026-12-26). It gives the answers of DEC-57 to the items of section 11.4, the acceptance of Increment 2 and the counts after DEC-57. (added 2026-12-26, DEC-57)

This record decides nothing. It changes no requirement, marker, decision, test result or replacement gate.

A gap in this record is a fact about main. It is not a defect of this record. The text of the first version is in git at commit `8c54947`. The text of the second version is in git at `66f6ed9`.

### 1.1 Sources

- 06-delivery-and-acceptance: sections 2.1, 2.3 (Increment 2 row) and 2.4, the index in section 5.2 and the test bodies.
- 03-access-control: sections 2.5, 2.8 and 2.9 (AC-27, AC-28, AC-29) and the tests in section 5.
- `docs/reviews/gate-i2-evidence.md`: sections 3, 3.1 and 4.
- 07-decision-register: DEC-36, DEC-37, DEC-42, DEC-44 to DEC-48, DEC-50, DEC-52 and DEC-53.
- `docs/acceptance/increment-2-catalogue.md` (packet 050) and its run on `66f6ed9`, `docs/reviews/increment-2-catalogue-run.md` (packet 098).
- `docs/reviews/live-acceptance-measurement.md` (packets 033, 053, 055, 056, 059 and 098) and `docs/reviews/increment-2-manual-sessions.md`.
- The specs, test plans and PR drafts of packets 028 to 097.

### 1.2 Packets merged between the first and the second version

The command `git log --merges 6d66c84..9f15750` lists these packet merges:

| Packet | Subject | PR | Merge commit |
|---|---|---|---|
| 028 | Live subscriptions and the per-recipient check | #81 | `fe01851` |
| 029 | Live project board (web) | #91 | `a4917a2` |
| 030 | Live task page and the open-editor notice | #92 | `b0234e3` |
| 032 | Live notifications and the polling fallback | #93 | `35ef09e` |
| 033 | Live acceptance measurement | #106 | `a9b407f` |
| 043 | Project-link change | #80 | `2926bf5` |
| 044 | Drag to another column with a drop position | #83 | `ff0b932` |
| 045 | Task create form with KX-06 | #82 | `54fca68` |
| 046 | FIX-02 generator | #84 | `0a1702a` |
| 047 | KX-09 column selector for phones | #85 | `ef96bcc` |
| 048 | e2e history state | #86 | `dfc61a1` |
| 049 | Tests for built behaviour | #88 | `da16cff` |
| 050 | Atomic Increment 2 catalogue | #87 | `01ae334` |
| 051 | Session-bound reads (DEC-48) | #90 | `e90e3b4` |
| 052 | Lock-wait test race | #89 | `acf4390` |
| 053 | Reconnect spread | #108 | `5c1b343` |
| 054 | Runtime pins | #107 | `2a39534` |
| 055 | Live pool follow-ups | #109 | `8c734e0` |
| 056 | Set-based access examination | #111 | `9f15750` |
| 057 | App test hardening | #110 | `804a639` |

The docs packets for the first version (PR #78) and for DEC-47 (PR #79) also merged in this range. Ten Dependabot updates merged on `main` directly.

### 1.3 Packets merged after `9f15750`

The command `git log --merges 9f15750..66f6ed9` lists these packet merges. "Row" names the row of the DEC-50.21 table that the packet closes.

| Packet | Subject | PR | Merge commit | Row |
|---|---|---|---|---|
| 058 | CI reliability | #114 | `8eb6ac7` | |
| 059 | Live follow-ups | #113 | `d9b6f8a` | |
| 060 | Increment 2 acceptance run | #112 | `6f3c43b` | |
| 061 | DEC-50 Increment 2 answers | #120 | `122e56c` | |
| 062 | Live examination pacing | #115 | `3073441` | |
| 063 | Manual sessions in e2e | #117 | `a35b8a9` | |
| 064 | Design system | #116 | `002d934` | |
| 065 | Increment 3 design | #121 | `96ac1d9` | |
| 066 | Public origin of the development demo (DEC-51) | #118 | `39b789b` | |
| 067 | Changelog fragments | #119 | `2ac535e` | |
| 068 | DEC-52 Increment 3 design answers | #122 | `5320518` | |
| 069 | Remove `run_notification_purge()` | #123 (batch) | `80d8b8d` | 6 |
| 070 | Browser case of the purge invalidation | #123 (batch) | `80d8b8d` | 4 |
| 071 | AT-108 first-frame tests | #123 (batch) | `80d8b8d` | 3 |
| 072 | Denied-write test setup | #123 (batch) | `80d8b8d` | 5 |
| 073 | Cache Storage before the first render | #130 | `bcb5feb` | 3 |
| 074 | Increment 2 catalogue answers | #124 | `e96993a` | 1 |
| 075 | Team board read API | #125 | `66d359a` | |
| 076 | Team board screen | #126 | `0e34840` | |
| 077 | Comments API and the link preview check | #131 | `02c519b` | |
| 078 | Increment 2 gap tests, API and web | #127 | `9e50f73` | 2 |
| 079 | Team board drag position | #128 | `db2b898` | |
| 080 | Increment 2 gap tests, live | #129 | `be7ed2f` | 2 |
| 081 | Live team board | #134 | `2349e10` | |
| 082 | Comments screen | #136 | `1f4a1c5` | |
| 083 | Changelog CI checks | #132 | `09f49b3` | |
| 084 | Field definitions API | #133 | `94f8e0e` | |
| 085 | AT-108 e2e after packet 073 | #137 | `7661c12` | 3 |
| 086 | Field values API | #135 | `6e55562` | |
| 087 | Bulk actions API | #138 | `85bf841` | |
| 088 | Status and comment notifications | #152 | `91ed8dc` | |
| 089 | Retire a team and the tasks of closed projects | #153 | `78c96a1` | |
| 090 | e2e live board preview token | #154 | `8ccbdc0` | |
| 091 | Board live paint | #155 | `f57469b` | 7 (fix of DEC-50.18 B) |
| 092 | mypy type fixes | #156 | `99ef12d` | |
| 093 | DEC-53 retirement | #157 | `14fc923` | |
| 094 | Person fields API | #158 | `750c5ff` | |
| 096 | Bulk selection screens | #159 | `c9395f6` | |
| 097 | Custom field filters and sort API | #160 | `66f6ed9` | |

- Row 7 is the AT-130 run on a quiet host. Hermes ran it with `make measure-at130` on `c9395f6`. Section 4.2 and the live measurement record, section 20, give the result.
- Packet 091 is the fix of DEC-50.18 B. The first quiet-host run on `85bf841` gave an invalid sample. Packet 090 fixed an e2e test that the packet 077 preview token broke.
- Packets 075 to 097 also deliver Increment 3 work. They are on the acceptance commit, so the rerun covers them.

## 2. How to read this record

### 2.1 Evidence

- "Evidence" means a test on main at `66f6ed9` that passed in the run of packet 098, or a record that the row names.
- The run record gives the state of each atomic child case: Pass, Fail, Manual pending, Gap, Deferred or Out of Increment 2. A pytest reference has the form `file::test`. A Vitest or Playwright reference gives the file and the test title in quotes.
- A Playwright case passes with the local `make e2e-dev` run of packet 098 on `66f6ed9`. `E2E` run 51535966591 on `66f6ed9` is the workflow run of DEC-47.11. Packet 098 did not read its result.
- The full `make e2e-dev` run had 118 passed, 2 failed and 11 skipped tests. The two failed checks of packet 063 (M2 and a stubbed M5 drag) passed alone in a rerun. The run record, section 2, gives both results.
- In review round 2, a full `make e2e-dev` run alone on the host had 120 passed, 0 failed and 11 skipped tests.
- The full runs alone in review rounds 3 and 4 gave the same counts.
- The 11 skipped tests are `test.fixme` cases of packet 063. They record known defects of the manual steps (run record, section 5.3, and section 8.3, item 7).
- A deferral does not supply evidence. A deferral is not automatic acceptance (DEC-37.2).

### 2.2 Status values

Each acceptance test, deferral and condition has exactly one status:

| Status | Meaning in this record |
|---|---|
| Pass | Every Increment 2 child case of the item is Pass, or Deferred with the four DEC-37.2 fields |
| Manual pending | Every child case is Pass, Deferred or Manual pending, and at least one is Manual pending |
| Gap | At least one child case is Gap, and none is Fail |
| Fail | At least one child case is Fail |

A case that is Out of Increment 2 does not count. Each deliverable in section 5 has one of three values: Built, Partly built or Not built.

## 3. GATE-I2 status

### 3.1 GATE-I2.P

GATE-I2.P (06, section 2.1) passed with DEC-37 on 2026-12-06. The gate record, section 4, holds the result. Nothing in this range changes it.

| Item | Result in the gate record | Source |
|---|---|---|
| 1. An approved option for each High finding | Present. 31 findings have an approved option. 12 are settled. 19 have an approved deferral of their evidence | Gate record, section 4, item 1. DEC-37.8 to DEC-37.13 |
| 2. An adopted Increment 2 default set | Present. DEC-31.1 adopts DEC-01 to DEC-14 | Gate record, section 4, item 2 |
| 3. Recorded foundation evidence | Present | Gate record, section 4, item 3. DEC-37.7 |

### 3.2 GATE-I2

- 12 High findings are settled. 19 have an approved deferral of their foundation evidence (gate record, section 3.1).
- DEC-42 and DEC-44 state "GATE-I2 passed (DEC-37)" as a fact.
- 8 deferrals are due at Increment 2 acceptance. Section 4.1 gives their state on `66f6ed9`. All 8 are Pass.
- The documents therefore treat GATE-I2 as passed for the start of Increment 2. The deferred evidence is part of Increment 2 acceptance.

### 3.3 Feature acceptance rule

06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14): "An increment is accepted when every atomic child case mapped to it passes." The run of the atomic catalogue on `66f6ed9` gives these totals:

| State | Child cases on `66f6ed9` | On `9f15750` | On `9f15750` with the manual results (DEC-50.8) |
|---|---|---|---|
| Pass | 423 | 321 | 326 |
| Fail | 4 | 1 | 1 |
| Manual pending | 2 | 9 | 2 |
| Gap | 3 | 111 | 111 |
| Deferred | 3 | 0 | 2 |
| **Increment 2 cases** | **435** | **442** | **442** |
| Out of Increment 2 | 7 | 0 | 0 |

- DEC-50.3, DEC-50.4 and DEC-50.5 move 7 cases out of Increment 2: AT-130.11 to AT-130.13, AT-95.12 to AT-95.14 and AT-111.8. Packet 074 (PR #124) applied them.
- 3 cases are Deferred with the four DEC-37.2 fields: AT-108.33 (DEC-50.10), AT-136.8 and AT-136.29 (DEC-50.8).
- David ran the manual sessions on 2026-12-18 on `8eb6ac7` (DEC-50.8). AT-31.1, AT-31.2, AT-31.4, AT-136.1 and AT-136.10 are Pass with these results.

The rule is not met yet. These 9 Increment 2 cases are not Pass and not Deferred:

| Case | Basis (catalogue) | State | Reason |
|---|---|---|---|
| AT-136.2 | C (KX-07, DEC-03) | Fail | The board shows no pending indicator while a Move to waits |
| AT-136.20 | C (KX-07, DEC-03) | Fail | The same, for a drag drop |
| AT-136.24 | C (KX-07, DEC-03) | Fail | The same, for a reorder |
| AT-136.3 | C (UX-01) | Fail | The board has no pending indicator for the failure state to replace. The task-detail part passes |
| AT-31.7 | P (UX-01, R-051) | Manual pending | Manual session M4 needs a screen reader |
| AT-136.9 | P (UX-01, R-051) | Manual pending | The M4 repeat of session M7 needs a screen reader |
| AT-136.11 | P (UX-01, R-051) | Gap | No measurement of the optimistic feedback target |
| AT-137.12 | C (FND-01) | Gap | Main has no risk/issue record. Risks and issues come in Increment 4 |
| AT-18.4 | C (AC-15) | Gap | Packet 077 refuses a combined text and link update before the link check |

Section 8 gives an item for each group. Section 10 gives the decision.

Rerun on `9a86c0d` (packet 128): 428 Pass, 0 Fail, 2 Manual pending, 1 Gap and 4 Deferred of 435 Increment 2 cases. The rule is still not met. AT-31.7, AT-136.9 (Manual pending) and AT-136.11 (Gap) still block it. Section 11 gives the details.

## 4. Deferrals and conditions due at Increment 2 acceptance

### 4.1 Deferrals of the gate record, section 3.1

| Finding | Increment 2 part | Evidence on `66f6ed9` | Status | Closing packet |
|---|---|---|---|---|
| R-001 (DEC-37.13, DEC-45.15) | The project-board and task-page part of AT-100 | AT-100: 3 Pass. AT-100.2: `api/tests/test_live_i2_gap_handoff.py::test_at100_2_refetches_match_with_detail_revision` | Pass | 028 (PR #81). AT-100.2: 080 (PR #129) |
| R-005 (DEC-37.12, DEC-45.15) | The viewer and project-board parts of AT-92 | AT-92: 13 Pass. AT-92.8 and AT-92.12: `api/tests/test_gap_order_api.py` | Pass | 028 (PR #81). AT-92.8 and AT-92.12: 078 (PR #127) |
| R-008 (DEC-37.8, DEC-47.1) | AT-105 must pass | AT-105.1 to AT-105.4 Pass | Pass | 043 (PR #80) |
| R-009 (DEC-37.9, revised by DEC-47.2) | The project-link move scenario of AT-106 | AT-106: 12 Pass. AT-106.7 and AT-106.12 with the paired grant write of DEC-50.6: `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` | Pass | 043 (PR #80). AT-106.7 and AT-106.12: 078 (PR #127) |
| R-014 (DEC-37.11, DEC-45.15) | The Increment 2 part of AT-107 | AT-107: 9 Pass. Two tabs during the access loss: `web/src/LiveGapTabs.test.tsx`. Two connections of one user: `api/tests/test_live_i2_gap_access.py` | Pass | 029 (PR #91). The seven gaps: 080 (PR #129) |
| N-002 (DEC-37.13, DEC-45.15) | The lock-order tests for column and task rows | `api/tests/test_lock_order_board.py::test_move`, `api/tests/test_lock_order_board.py::test_team_change`, `api/tests/test_lock_order_concurrency.py::test_opposite_moves_across_two_columns`, `api/tests/test_lock_order_concurrency.py::test_adversarial_opposite_column_order_deadlocks` passed | Pass | 035 (PR #72) |
| N-005 (DEC-37.12, DEC-45.15) | AT-65 and AT-90 show no replay after a reconnect | AT-90: 5 Pass. AT-65: 9 Pass. AT-65.9 now uses a real reconnect, and AT-90.3 and AT-90.4 reconnect after an access loss (`web/src/LiveGap.test.tsx`). AT-90.5 checks the not-found answer (`api/tests/test_live_i2_gap_access.py`) | Pass | 028 (PR #81), 029 (PR #91), 030 (PR #92). The gaps: 080 (PR #129) |
| N-017 (DEC-37.13) | AT-108 | AT-108: 39 Pass, 1 Deferred. The purge before the first frame or render: 071, 073 and 085. AT-108.5, AT-108.6, AT-108.12, AT-108.22, AT-108.23 and AT-108.34: 080. AT-108.33 is Deferred (DEC-50.10) | Pass | 029 (PR #91), 034 (PR #71), 071 (PR #123), 073 (PR #130), 080 (PR #129), 085 (PR #137) |

Not due at Increment 2 acceptance: R-002 (DEC-45.15, build-plan condition 3).

| Status | Count on `66f6ed9` | Count on `9f15750` |
|---|---|---|
| Pass | 8 | 2 |
| Gap | 0 | 6 |
| Not built | 0 | 0 |
| Total | 8 | 8 |

### 4.2 Other conditions before Increment 2 acceptance

| Condition | Source | Evidence on `66f6ed9` | Status | Closing packet |
|---|---|---|---|---|
| AT-102 still runs in Increment 2 | DEC-37.14 | AT-102: 11 Pass. The closure clock of AT-102.7, AT-102.9 and AT-102.10 starts at the commit (`api/tests/test_live_i2_gap_handoff.py`) | Pass | 028 (PR #81). The seven gaps: 080 (PR #129) |
| Outbox lock wait at the FIX-02 workload | DEC-37.10, DEC-50.17 | Measured on a throwaway PostgreSQL 17.12 container. Highest p95 7.9 ms, below the 50 ms review trigger (live measurement record, section 4.2). DEC-50.17 defers the run on the central instance with the four DEC-37.2 fields, until the instance exists. The open run does not block Increment 2 acceptance | Deferred (DEC-50.17) | 033 (PR #106), 046 (PR #84) |
| Access-change wait at the workload | DEC-37.15 | Measured (live measurement record, sections 5.2 and 15). DEC-37.15 sets no threshold | Measured | 033 (PR #106) |
| Every protected write uses the helper, with an inventory test | DEC-37.9 | `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`, `api/tests/test_write_inventory.py::test_adversarial_write_without_helper_detected` passed | Pass | 018 |
| Condition 1, late notifications | DEC-45, build-plan condition 1 | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff`, `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` passed. AT-64.13 Pass | Pass | 031 (PR #75), 032 (PR #93) |
| Condition 2, purge invalidation on a connected client | DEC-45 condition 2, DEC-47.15, DEC-50.19 | `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)". It runs the real purge, outbox, hub, Nginx and WebSocket in a browser. AT-64.8 and AT-64.10 Pass | Pass | 070 (PR #123) |
| Condition 4, the operational-task part of AT-86 | DEC-45, build-plan condition 4 | AT-86.1 to AT-86.3 Pass | Pass | 028 (PR #81) |
| R-038 live workload test, reconnect burst | DEC-45.12, PM-131 B | Pass after packets 053, 055 and 056 (live measurement record, section 15.7). Packet 059 kept it at Pass (sections 16 to 19). The write response p95 stays over one second in the burst cases. The tool gives it no verdict | Pass | 053 (PR #108), 055 (PR #109), 056 (PR #111) |
| AT-130 on a quiet host | DEC-50.18 | Run `2570a4ac191e` on `c9395f6`: p95 618.7 ms of 200 changes, 0 misses, valid sample. The earlier run `bf4f2c972f90` on `85bf841` was an invalid sample. Packet 091 fixed the paint path. Between `c9395f6` and `66f6ed9` only packet 097 changed, and no file of the paint path or the live hub changed (live measurement record, section 20.4) | Pass | 091 (PR #155), run of DEC-50.21 row 7 |
| Remove `run_notification_purge()` | DEC-50.11 | The function and its test are gone from main. No AT case | Done | 069 (PR #123) |
| The real 403 of the denied task writes and of "Create project" | DEC-50.20 | `e2e/tests/manual-m5-real-denied.spec.ts`, five task write tests and the option D test, and `api/tests/test_demo_fixture.py::test_kiosk_task_writes_are_denied` passed | Pass | 072 (PR #123) |

## 5. Increment 2 deliverables

The deliverables come from the Increment 2 row of 06, section 2.3, and from section 2.4.

| Deliverable (06 text) | Status | Packets and PRs | Note |
|---|---|---|---|
| Project/task creation | Built | 012 (#37), 013 (#39), 045 (#82) | Packet 045 adds the KX-06 assignees and notes before save (DEC-47.16) |
| Project board | Built | 012, 013, 017 | |
| Task detail | Built | 019 (#56), 024 (#59) | The KX-07 usable position comes in Increment 3 (DEC-47.17) |
| Status control and drag | Partly built | 012, 013, 017, 044 (#83) | Packet 044 adds the drag to another column with a drop position (DEC-47.3). The board shows no pending indicator for a Move to, a drop or a reorder (AT-136.2, AT-136.20, AT-136.24, AT-136.3 Fail) |
| Stable ordering | Built | 017 (#51) | |
| Selected board filters | Built | 024 (#59) | |
| Selected search/My tasks basics | Built | 024 (#59), 037 (#66) | AT-137.12 needs a risk/issue record, which comes in Increment 4 |
| Canonical permission checks | Built | 012, 019, 024, 036, 037, 039, 043 | AT-18.4: packet 077 (#131) refuses a combined text and link update before the link check |
| Concurrency feedback | Built | 012, 013, 019, 030 | |
| Assignment notifications | Built | 019, 031 (#75), 032 (#93) | |
| Activity for the task actions of this increment | Built | 012, 019, 043 | |
| Live board (RT-01, RT-02, RT-07) | Built | 026, 027, 028 (#81), 029 (#91), 091 (#155) | |
| Live task detail | Built | 030 (#92) | |
| Open-editor change notice (RT-03) | Built | 030 (#92) | |
| Live notifications with the polling fallback (RT-04) | Built | 032 (#93) | |
| Live traffic excluded from the idle clock (RT-05) | Built | 027, 029, 032 | AT-66.2 Pass (080, #129) |
| Live-event access checks (AC-27) | Built | 026, 027, 028, 053, 055, 056, 059, 062 | |
| Administration screens | Built | 018 (#53) | |
| Create project and task, move it, reload persistence | Built | 012, 013 | |
| Use keyboard/narrow view | Built | 013, 017, 024, 047 (#85) | The manual sessions M1 to M3 passed on `8eb6ac7` on 2026-12-18. M4 stays Manual pending (DEC-50.8). Packet 063 (#117) automates the checks of M1 to M5 and M7 |
| Deny unauthorized direct requests | Built | 012, 017, 019, 024, 031, 037, 043 | |
| A second user sees the move within about 1 second without refresh | Built | 028, 029, 033 (#106), 091 (#155) | AT-130.1 Pass on a quiet host (DEC-50.18): p95 618.7 ms |
| Run the atomic I2 catalogue | Run on `66f6ed9` | 050 (#87), 060, 098 | The run record holds the result |
| Manual card order with drag and non-drag reorder (KX-04, KX-10) | Built | 017, 044 | |
| Board Sort by on standard fields (KX-11) | Built | 017 | |
| Display IDs on cards and in search (KX-02, FND-01) | Built | 012, 013, 037 | |
| Start-up catch-up: export file expiry (C, JOB-03) | Moved to Increment 6 | DEC-47.5 | |
| Start-up catch-up: outbox and session purge (P, OPS-01 note) | Built | 026, 027 | AT-133.2, AT-133.4 and AT-133.6 Pass (078, #127) |
| Section 2.4 slice without its live part | Built | 012, 013 | DEC-36 |
| Section 2.4 live part | Built | 028, 029, 033, 091 | AT-130.1 Pass (DEC-50.18) |

## 6. Acceptance tests with an Increment 2 part

### 6.1 Results for the Increment 2 parts of the parent tests

The counts come from the run record. They cover the Increment 2 child cases only. TEST-01 reports a parent as passed only when all its child cases pass. So the full parent verdict stays pending until the parts of later increments run.

| AT | Pass | Fail | Manual pending | Gap | Deferred | Status of the Increment 2 part | Open Increment 2 cases |
|---|---|---|---|---|---|---|---|
| AT-01 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-05 | 8 | 0 | 0 | 0 | 0 | Pass | none |
| AT-06 | 3 | 0 | 0 | 0 | 0 | Pass | none |
| AT-07 | 9 | 0 | 0 | 0 | 0 | Pass | none |
| AT-13 | 4 | 0 | 0 | 0 | 0 | Pass | none |
| AT-28 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-31 | 8 | 0 | 1 | 0 | 0 | Manual pending | AT-31.7 (Manual pending) |
| AT-37 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-62 | 20 | 0 | 0 | 0 | 0 | Pass | none |
| AT-63 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-64 | 13 | 0 | 0 | 0 | 0 | Pass | none |
| AT-65 | 9 | 0 | 0 | 0 | 0 | Pass | none |
| AT-66 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-95 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-96 | 13 | 0 | 0 | 0 | 0 | Pass | none |
| AT-97 | 13 | 0 | 0 | 0 | 0 | Pass | none |
| AT-98 | 15 | 0 | 0 | 0 | 0 | Pass | none |
| AT-130 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-133 | 6 | 0 | 0 | 0 | 0 | Pass | none |
| AT-136 | 21 | 4 | 1 | 1 | 2 | Fail | AT-136.2 (Fail), AT-136.20 (Fail), AT-136.24 (Fail), AT-136.3 (Fail), AT-136.8 (Deferred), AT-136.9 (Manual pending), AT-136.29 (Deferred), AT-136.11 (Gap) |
| AT-137 | 12 | 0 | 0 | 1 | 0 | Gap | AT-137.12 (Gap) |
| AT-139 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-15 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-16 | 7 | 0 | 0 | 0 | 0 | Pass | none |
| AT-17 | 5 | 0 | 0 | 0 | 0 | Pass | none |
| AT-18 | 5 | 0 | 0 | 1 | 0 | Gap | AT-18.4 (Gap) |
| AT-22 | 5 | 0 | 0 | 0 | 0 | Pass | none |
| AT-24 | 9 | 0 | 0 | 0 | 0 | Pass | none |
| AT-38 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-39 | 5 | 0 | 0 | 0 | 0 | Pass | none |
| AT-41 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-83 | 3 | 0 | 0 | 0 | 0 | Pass | none |
| AT-86 | 3 | 0 | 0 | 0 | 0 | Pass | none |
| AT-88 | 9 | 0 | 0 | 0 | 0 | Pass | none |
| AT-89 | 8 | 0 | 0 | 0 | 0 | Pass | none |
| AT-90 | 5 | 0 | 0 | 0 | 0 | Pass | none |
| AT-92 | 13 | 0 | 0 | 0 | 0 | Pass | none |
| AT-100 | 3 | 0 | 0 | 0 | 0 | Pass | none |
| AT-102 | 11 | 0 | 0 | 0 | 0 | Pass | none |
| AT-105 | 4 | 0 | 0 | 0 | 0 | Pass | none |
| AT-106 | 12 | 0 | 0 | 0 | 0 | Pass | none |
| AT-107 | 9 | 0 | 0 | 0 | 0 | Pass | none |
| AT-108 | 39 | 0 | 0 | 0 | 1 | Pass | AT-108.33 (Deferred) |
| AT-110 | 6 | 0 | 0 | 0 | 0 | Pass | none |
| AT-111 | 7 | 0 | 0 | 0 | 0 | Pass | none |

Out of Increment 2: AT-95.12 to AT-95.14 (DEC-50.4), AT-111.8 (DEC-50.5) and AT-130.11 to AT-130.13 (DEC-50.3).

### 6.2 Counts for the Increment 2 parts

| Status of the Increment 2 part | Count on `66f6ed9` | Tests |
|---|---|---|
| Pass | 41 | AT-01, AT-05, AT-06, AT-07, AT-13, AT-28, AT-37, AT-62, AT-63, AT-64, AT-65, AT-66, AT-95, AT-96, AT-97, AT-98, AT-130, AT-133, AT-139, AT-15, AT-16, AT-17, AT-22, AT-24, AT-38, AT-39, AT-41, AT-83, AT-86, AT-88, AT-89, AT-90, AT-92, AT-100, AT-102, AT-105, AT-106, AT-107, AT-108, AT-110, AT-111 |
| Manual pending | 1 | AT-31 |
| Gap | 2 | AT-137, AT-18 |
| Fail | 1 | AT-136 |
| Total | 45 | |

The second version counted 13 Pass, 1 Manual pending, 30 Gap and 1 Fail among 45 tests.

### 6.3 Parts that a decision moves to a later increment

These parts give no Increment 2 case. The catalogue, section 10, lists each one with its source. The main decisions are:

- DEC-47.4: the AT-06 team board, in Increment 3.
- DEC-47.5: the export parts of AT-130 and AT-133, in Increment 6.
- DEC-47.7: the AT-31 screen sizes and WCAG 2.2 evaluation, final in Increment 7.
- DEC-47.2: the AT-106 bulk team change (Increment 3) and RAG change (Increment 4).
- DEC-47.17: the KX-07 usable position, in Increment 3.
- DEC-45.15: the team board parts of AT-92, AT-100 and AT-107, and AT-101 and AT-104.
- DEC-50.3: the team board, two-board and project page samples of AT-130 (AT-130.11 to AT-130.13), in Increments 3 and 4.
- DEC-50.4: the comment, team-change and restore parts of AT-95 (AT-95.12 to AT-95.14), in Increments 3 and 4.
- DEC-50.5: the audit of the refused downgrade (AT-111.8) is not a case.
- The 06 index: the team board, project page, archive, comment and CSV parts.

## 7. Gaps and the remaining build plan

### 7.1 Build-plan order

Every packet of spec 025, "Build plan", and of DEC-47.18 merged. Every row of the DEC-50.21 table merged or ran. No build packet of DEC-47 or DEC-50 is left before Increment 2 acceptance.

### 7.2 Gaps of the earlier versions

Each row has one of three states. Closed: the packet and PR close every case of the gap. Open: at least one case is Gap, Fail or Manual pending. Moved: a decision places the work in a later increment.

| Closing packet in the first version | Gap | State on `66f6ed9` |
|---|---|---|
| 028 | AT-83, AT-86, AT-88 and AT-90 server parts, AT-100, AT-92, AT-102, AT-89 event frames, condition 2 | Closed. 028 (PR #81) built the subscriptions. 078 (PR #127) closed AT-92.8 and AT-92.12. 080 (PR #129) closed AT-88, AT-89, AT-90.5, AT-100.2 and AT-102. 070 (PR #123) closed condition 2 |
| 028 | The order after a `LISTEN` reconnect (spec 027, "Follow-ups") | Closed (028, PR #81, spec 028, "Order after a `LISTEN` reconnect") |
| 029 | The board parts of AT-62 and AT-65. The client parts of AT-66 and AT-90. The AT-96 live bullet, AT-107, the AT-108 live parts and N-005. The AT-31 live announcements and the section 2.4 live part | Open. 080 (PR #129) closed AT-62, AT-65.6, AT-66.2, AT-90.3, AT-90.4 and AT-107. 071, 073 and 085 closed the AT-108 before-render cases. AT-130.1 passed on a quiet host after 091 (PR #155). Remaining: AT-31.7 (Manual pending, screen reader) |
| 029 | AT-132 (RT-07 part) | Moved (06 index, TEST-01, Increment 7) |
| 030 | Live task detail: AT-63, AT-62 and AT-65 task detail parts | Closed. 080 (PR #129) closed AT-65.9 with a real reconnect |
| 032 | AT-64 assignment part, AT-66 polling part, condition 2 | Closed. 070 (PR #123) closed AT-64.8 and AT-64.10 |
| 033 | AT-130, the AT-31 and AT-136 manual sessions, the outbox lock wait, the access-change wait, the hand-off bounds | Open. AT-130.1 Pass (DEC-50.18). AT-130.11 to AT-130.13 moved (DEC-50.3). The central instance run is deferred (DEC-50.17). M6 and M9 are deferred (DEC-50.8). Remaining: M4 and the M4 repeat of M7 (AT-31.7, AT-136.9, Manual pending) |
| No packet planned | The project-link change: AT-17, AT-18, AT-105, the AT-106 project-link scenario, AT-95 bullet 6 and AT-98 | Open. 078 (PR #127) closed AT-106.7 and AT-106.12 (DEC-50.6). AT-95 bullet 6 moved (DEC-50.4). Remaining: AT-18.4. Packet 077 (PR #131) changed its test to the `422 link_with_detail_change` refusal (section 8, item 5) |
| No packet planned | The AT-106 bulk team change and RAG scenarios | Moved (DEC-47.2, Increments 3 and 4) |
| No packet planned | A drag to another column with a drop position | Closed (044, PR #83) |
| No packet planned | Tests for built behaviour of DEC-47.6 | Closed (049, PR #88) |
| No packet planned | Other "not run" bullets. Keyboard activation alone (AT-31, AT-96), AT-137 cursor content, AT-110 rerun, AT-111 audit, AT-38 and AT-41 viewer task read, AT-15 two routes | Closed. 078 (PR #127) closed AT-96.1, AT-137.9, AT-110.5, AT-111.2, AT-111.7, AT-38.7, AT-41.4, AT-15.3 and AT-15.6. AT-111.8 moved out (DEC-50.5) |
| No packet planned | AT-06 on a team board | Moved (DEC-47.4, Increment 3) |
| No packet planned | AT-133 export file expiry and the AT-130 export bullet | Moved (DEC-47.5, Increment 6) |
| No packet planned | AT-136 UX-01 checklist record | Open. 080 (PR #129) closed AT-136.13, AT-136.16, AT-136.21, AT-136.25 and AT-136.28. 072 (PR #123) added the real 403 of AT-136.1. Remaining: AT-136.2, AT-136.3, AT-136.20 and AT-136.24 (Fail), AT-136.11 (Gap) and AT-136.9 (Manual pending) |
| No packet planned | The KX-09 column selector | Closed (047, PR #85) |
| No packet planned | AT-31 screen sizes and WCAG 2.2 evaluation | Moved (DEC-47.7, DEC-50.14, Increment 7) |
| No packet planned | KX-06 in the task create form | Closed (045, PR #82) |
| No packet planned | KX-07 usable position | Moved (DEC-47.17, Increment 3) |
| Packet not numbered | AT-108 shared storage after a sign-in in a new tab (PM-34 A), the failed purge (PM-37 A) | AT-108.33: Deferred (DEC-50.10). PM-37 A: open. When a Cache Storage delete fails, the tab shows "Loading." and no data, and it opens nothing. Packet 073 tests this in `web/src/AppFirstRender.test.tsx` "a failed Cache Storage step hides the content and opens nothing". It fails closed. It is not a catalogue case |
| Spec 029, "Risks and open items" | A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change | Open. It is not a catalogue case. No packet has a number |
| No packet planned | The FIX-02 scale profile | Closed (046, PR #84) |
| No packet planned | The atomic I2 catalogue | Closed (050, PR #87). Packets 060 and 098 ran it |
| Second version, section 8 | Gap cases of built behaviour (DEC-50.7) | Closed except AT-136.11 and AT-137.12. 078 (PR #127) and 080 (PR #129) name both as deferral candidates. No DEC defers them (section 8, items 3 and 4) |

### 7.3 Parallel packets that are not on the acceptance commit

Every packet that DEC-50.21 names is on `66f6ed9`.

Hermes checked GitHub on 2026-12-24 at 11:55 UTC. No PR was open. Three PRs merged at 11:53 UTC, after `66f6ed9`. They are #161 (packet 095, AT-101 validation), #162 (packet 099, field administration screens) and #163 (packet 102, card field and picker API). The record stays on `66f6ed9`.

The run record, section 7, gives the read-only check of the three merges. It found no change to the state of an Increment 2 case. This check reads files only. No test ran on `origin/main`.

## 8. Items for the approver

Each item gives the facts, the options that the documents contain and a recommendation. This record does not answer the items. A deferral needs an owner, reason, impact and replacement gate (DEC-37.2).

### 8.1 Items that DEC-47 answered

The last column gives the state of the work on `66f6ed9`, with the three states of section 7.2:

| Item | Subject | Answer and state of the work |
|---|---|---|
| 1 | Project-link packet | DEC-47.1. Closed: 043 (PR #80). AT-106.7 and AT-106.12: 078 (PR #127, DEC-50.6) |
| 2 | R-009 gate and DEC-45.15 | DEC-47.2. Closed: R-009 is Pass (section 4.1) |
| 3 | Drag to another column | DEC-47.3. Closed (044, PR #83) |
| 4 | AT-06 index entry | DEC-47.4. Moved (Increment 3) |
| 5 | Export parts of AT-133 and AT-130 | DEC-47.5. Moved (Increment 6) |
| 6 | Tests for built behaviour | DEC-47.6. Closed (049, PR #88) |
| 7 | UX-01 checklist and AT-31 | DEC-47.7, DEC-47.8. Open: AT-31.7 and AT-136.9 are Manual pending (section 8.3, item 1). AT-136.2, AT-136.3, AT-136.20 and AT-136.24 are Fail (item 2) |
| 8 | FIX-02 scale profile | DEC-47.9. Closed (046, PR #84) |
| 9 | Atomic I2 catalogue | DEC-47.10. Closed (050, PR #87). Packets 060 and 098 ran it |
| 10 | Playwright results as evidence | DEC-47.11. Closed (decision). Section 8.3, item 6, gives the runs on `66f6ed9` that this record did not read |
| 11 | One large frame in its own transaction | DEC-47.12. Closed (033, PR #106, live measurement record, section 5.2) |
| 12 | Demo slice and Increment 2 delivery | DEC-47.13. Open: DEC-37.16 waits for the Increment 2 acceptance tests (section 10) |
| 13 | Order of the remaining work | DEC-47.14. Closed: every packet merged |
| 14 | Connected-client test of condition 2 | DEC-47.15. Closed (070, PR #123) |
| 15 | KX-06 and KX-07 | DEC-47.16: Closed (045, PR #82). DEC-47.17: Moved (Increment 3) |

### 8.2 Items that DEC-50 answered

The second version of this record gave items 1 to 15. DEC-50 answered them on 2026-12-20. The second version keeps the facts and the options (git, `66f6ed9`).

| Item | Subject | Answer | State of the work on `66f6ed9` |
|---|---|---|---|
| 1 | The six questions of the catalogue | DEC-50.1 to DEC-50.6 | Closed. 074 (PR #124) applied DEC-50.1, DEC-50.3, DEC-50.4 and DEC-50.5 to 06 and 03. 078 (PR #127) added the paired grant write of DEC-50.6. DEC-50.2 needs no packet |
| 2 | Gap cases of built behaviour | DEC-50.7 | Open. 078 (PR #127) and 080 (PR #129) closed 85 cases. AT-136.11 and AT-137.12 have no test (items 3 and 4). Four `test.fails` cases show missing behaviour (item 2) |
| 3 | The manual sessions | DEC-50.8 | Open. M1, M2, M3, M5 and M8 passed. M6 and M9 are deferred. M4 and the M4 repeat of M7 wait for a screen reader (item 1) |
| 4 | The AT-108 before-render cases | DEC-50.9 | Closed. 071 (PR #123), 073 (PR #130) and 085 (PR #137) |
| 5 | AT-108.33 shared storage | DEC-50.10 | Closed (deferral). AT-108.33 is Deferred |
| 6 | `run_notification_purge()` | DEC-50.11 | Closed (069, PR #123) |
| 7 | Session reconciliation cadence | DEC-50.12 | Closed. Packet 061 (PR #120) amended DEC-45.8 and ADR-0009 |
| 8 | The catalogue as the input | DEC-50.13 | Closed. The catalogue does not change |
| 9 | AT-31 screen sizes and WCAG 2.2 | DEC-50.14 | Closed (decision). Moved to Increment 7 |
| 10 | The demo slice and DEC-37.16 | DEC-50.15 | Open. DEC-37.16 waits for the Increment 2 acceptance tests (section 10) |
| 11 | GitHub run results on `9f15750` | DEC-50.16 | Closed. Item 6 asks the same for `66f6ed9` |
| 12 | The outbox lock wait on the central instance | DEC-50.17 | Closed (deferral). The run waits for the central instance |
| 13 | AT-130.1 on a quiet host | DEC-50.18 | Closed. 091 (PR #155) fixed the paint path. Run `2570a4ac191e` passed (section 4.2) |
| 14 | Condition 2, the browser case | DEC-50.19 | Closed (070, PR #123) |
| 15 | The denied writes (403) of the UX-01 checklist | DEC-50.20 | Closed (072, PR #123) |

### 8.3 Current items

1. **AT-31.7 and AT-136.9 wait for a screen reader session.**
   - Facts: AT-31.7 and AT-136.9 are P (UX-01, R-051). Manual session M4 and the M4 repeat of M7 need a screen reader. No screen reader was available on 2026-12-18 (DEC-50.8).
   - Facts: the automated checks of packet 063 pass on `66f6ed9`. The M4 check passes, and the two M7 tests also pass. DEC-50.8 says that these tests do not replace the screen reader session. The M4 check:
     - `e2e/tests/manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9): live changes of A never move the focus of B, never interrupt a drag and keep the typed text"
   - Facts: the sessions of 2026-12-18 ran on `8eb6ac7`. Packets 064 (design system), 073, 076, 082, 085, 091 and 096 changed the web screens after that commit. DEC-50.8 records the results. M8 (AT-136.10, the design-system item) has no automated check.
   - Options: A. David runs M4 and the M4 repeat of M7 with a screen reader (for example NVDA on Windows 11) on the acceptance commit. B. a DEC defers AT-31.7 and AT-136.9 with the four DEC-37.2 fields. An example gate is the moderated session of DEC-50.8 before the pilot, in Increment 7.
   - Recommendation: A, if a screen reader is available. The session is short, and it closes both cases. Repeat M8 in the same session, because packet 064 changed the design system after `8eb6ac7`. B only if no screen reader is available before the planned delivery.
   - Update (rerun on `9a86c0d`, packet 128): both cases stay Manual pending. Packet 105 fixed the focus and announcement defects first. `docs/reviews/increment-2-manual-sessions.md` names the demo address and the changed board controls for the session. Section 11.4 gives the item.

2. **The board shows no pending indicator (AT-136.2, AT-136.20, AT-136.24 and AT-136.3 Fail).**
   - Facts: AT-136.2, AT-136.20 and AT-136.24 are C (KX-07, DEC-03). KX-07 says "Show pending, saved, denied and conflict states". AT-136.3 is C (UX-01).
   - Facts: packet 080 (PR #129) adds `test.fails` cases in `web/src/PendingFeedback.test.tsx`. During a held Move to, drop or reorder, the board keeps the card still and turns off the buttons. It shows no visible pending indicator. A failed Move to therefore has no pending indicator to replace.
   - Facts: the task-detail form shows "Saving." and then "Saved." or the failure. Those cases pass (AT-136.13 and AT-136.28).
   - Facts: DEC-50.7 does not select option C, a partial test as evidence. So turned-off buttons alone do not count.
   - Options: A. a small web packet adds a visible pending indicator on the board for Move to, drag drop and reorder. The failure state replaces it. The packet removes the four `test.fails` marks. B. a DEC defers the four cases with the four DEC-37.2 fields.
   - Recommendation: A. The cases are C and the work is built Increment 2 behaviour, so DEC-50.7 option B (a feature of a later increment) does not fit. The `test.fails` cases already define the expected result.
   - Update (rerun on `9a86c0d`, packet 128): packet 105 (PR #170) applied option A. AT-136.2, AT-136.3, AT-136.20 and AT-136.24 pass on `9a86c0d`. Closed.

3. **AT-136.11 has no measurement of the optimistic feedback target.**
   - Facts: AT-136.11 is P (UX-01, R-051). It measures the optimistic feedback time of the actions and devices that UX-01 names.
   - Facts: packet 080 writes no test. Three of the four board actions show no pending feedback to time (item 2). A measurement of a part is option C of DEC-50.7, which David did not select.
   - Facts: the PR draft of packet 080 proposes a deferral until the board pending indicator exists. Then a Playwright measurement times each action from the input to the first frame with the feedback.
   - Options: A. the packet of item 2, option A, also adds the Playwright measurement. B. a DEC defers AT-136.11 with the four DEC-37.2 fields, until the board pending indicator exists.
   - Recommendation: A, together with item 2, option A. It closes the case with one packet. B if item 2 is deferred.
   - Update (rerun on `9a86c0d`, packet 128): packet 105 added `e2e/tests/feedback-timing.spec.ts`. It measures Chromium only, at two sizes. AT-136.11 stays Gap with "Partial:". Section 11.4 gives the new item.

4. **AT-137.12 needs a risk/issue record.**
   - Facts: AT-137.12 is C (FND-01). It searches for an `RI-` term and expects no risk/issue in the results.
   - Facts: main has no risk/issue record. Risks and issues come in Increment 4. Packet 078 (PR #127) writes no partial test, because DEC-50.7 does not select option C.
   - Facts: DEC-50.7, option B, says: "a DEC defers named cases with the four DEC-37.2 fields". It applies only to a case that needs a feature of a later increment.
   - Options: A. a DEC defers AT-137.12 with the four DEC-37.2 fields, to the packet that adds risk/issue records in Increment 4. B. a DEC moves the case out of Increment 2, as DEC-50.3 did for AT-130.11 to AT-130.13.
   - Recommendation: A. The case needs a feature of a later increment, which is the DEC-50.7 option B rule.
   - Answer (2026-12-24): DEC-54.1, option A. It defers AT-137.12 to the Increment 4 packet that adds risk/issue records. The case state of this record does not change.

5. **AT-18.4: a combined text and link update now gets 422.**
   - Facts: AT-18 is C: "The same authorisation check runs if the link is submitted within a general task update." Catalogue case AT-18.4 expects: "The link check applies to the whole update."
   - Facts: packet 077 (PR #131) refuses every `PATCH` with `project_id` and also `title`, `description` or `team_id`, with `422 link_with_detail_change` (spec 077, spec 065, round 3). The body alone decides it, before the link check. The reason is the link preview token: the write must publish exactly the previewed description.
   - Facts: `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` now asserts the 422 for a Contributor and for the owner, and that nothing commits. On `9f15750`, it asserted the denial for the Contributor and the success for the owner.
   - Facts: a link change alone in a general update still gets the link check (AT-18.3 Pass). A denied request still gets the same answer as for a missing task (DEC-37.8), because the body alone decides the 422.
   - Options: A. a DEC states that the 422 refusal of a combined update meets AT-18.4, because no text commits without the link check. The text of AT-18 and the catalogue do not change. B. a code packet allows the combined update again, with the link check over the whole update. This conflicts with the preview token design of spec 065.
   - Recommendation: A. The refusal is stricter than the case, and it keeps the preview token design of Increment 3.
   - Answer (2026-12-24): DEC-54.2, option A. The `422 link_with_detail_change` refusal meets AT-18.4. The case state of this record does not change.

6. **GitHub run results on `66f6ed9` that this record did not read.**
   - Facts: `E2E` run 51535966591 and `CI` run 51535966795 ran on `66f6ed9`. The run environment of packet 098 denies `gh`, so this record did not read them.
   - Facts: the local `make e2e-dev` and `make test` runs of packet 098 on `66f6ed9` give the results of the run record, section 2.
   - Options: A. David confirms both run results, as DEC-50.16 did for `9f15750`. B. a later run record reads them.
   - Recommendation: A. The `E2E` run is the acceptance evidence of DEC-47.11.
   - Update (rerun on `9a86c0d`, packet 128): section 11.2 gives `CI` run 51923294016 and `E2E` run 51923294090 on `9a86c0d`.

7. **Spec 063 found focus and announcement defects that no DEC answers.**
   - Facts: packet 063 (PR #117) automated the manual sessions. Spec 063, "Questions for David", items 1 to 5, lists defects that the manual run of 2026-12-18 did not report. No DEC answers them.
   - Facts: a keyboard reorder and a pending create lose the focus, because the board sets `disabled` on the focused button (item 1). The focus goes to the page after six more actions (item 3). A second change of the same user is not announced again (item 4). The editor form shows no current title after a Save conflict (item 5).
   - Facts: 11 `test.fixme` cases hold these checks, so `make e2e-dev` skips them. The run record, section 5.3, maps them to AT-31.1, AT-31.4, AT-31.7 and AT-136.1.
   - Facts: the case outcomes stay Pass. AT-31.1 asks that the journey completes without a pointer, and AT-31.4 that each control works. The main checks pass, and DEC-50.8 records the manual passes. The defects are against steps of the manual script.
   - Options: A. a fix packet applies the recommendations of spec 063, items 1, 3, 4 and 5, and removes the `test.fixme` marks. B. a DEC accepts the defects for Increment 2. C. a DEC defers them with the four DEC-37.2 fields.
   - Recommendation: A, in the web packet of item 2. Item 1 and the board pending indicator touch the same `disabled` handling of the board. The screen reader session of item 1 then sees the fixed focus.
   - Update (rerun on `9a86c0d`, packet 128): packet 105 applied option A. The 11 checks run with no `test.fixme` mark and pass on `9a86c0d`. Closed.

## 9. Follow-ups

This record changes no requirement, decision or test. A later packet can fix these stale or inconsistent statements:

1. `docs/reviews/gate-i2-evidence.md`, N-017 and section 8, item 10: packets 016, 029 and 034 and DEC-39 deliver the parts that they list as open.
2. `docs/requirements/06-delivery-and-acceptance.md`, the DEC-38 note: "the AT-108 browser cases are open item OI-16". Packet 034 runs them.
3. `docs/specs/025-live-updates-design.md`, "Replacement gates": the R-002 and N-005 rows give "Increment 3" for the whole AT-101. DEC-45, build-plan condition 3, sets a later validation packet.
4. `docs/specs/025-live-updates-design.md`, packet 030: two "Migration:" lines.
5. `CLAUDE.md` lists the operator commands without `notifications-purge` (spec 031, "Follow-ups").
6. `docs/test-plans/018-admin-screens.md`: "The P downgrade after a warning waits for a decision". DEC-41.2 decided the refusal.
7. `docs/specs/031-notification-inbox.md`, line 136, still says that the timer calls `run_notification_purge()`. The timer calls `_run_purge()`, and packet 069 removed the function.
8. 06-delivery-and-acceptance: the result notes that specs 043, 044, 045 and 047 propose in their "Follow-ups".
9. `docs/reviews/live-acceptance-measurement.md`, the status line and "Not in this record". They still say that the manual items are not run. They also say that AT-130.11 to AT-130.13 wait for decision Q3. DEC-50.8 and DEC-50.3 answer both.

## 10. Decision for David

### 10.1 What the rule asks
06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14): "An increment is accepted when every atomic child case mapped to it passes." A deferral is not automatic acceptance (DEC-37.2).

### 10.2 What still blocks the rule on `66f6ed9`
9 of the 435 Increment 2 cases are not Pass and not Deferred:

| Group | Cases | State | Section 8.3 item |
|---|---|---|---|
| Screen reader session | AT-31.7, AT-136.9 | Manual pending | 1 |
| Board pending indicator | AT-136.2, AT-136.20, AT-136.24, AT-136.3 | Fail | 2 |
| Optimistic feedback measurement | AT-136.11 | Gap | 3 |
| Risk/issue search | AT-137.12 | Gap | 4 |
| Combined text and link update | AT-18.4 | Gap | 5 |

DEC-54 (2026-12-24) answers items 4 and 5. DEC-54.1 defers AT-137.12 to Increment 4. DEC-54.2 states that the 422 refusal meets AT-18.4. The states in this table are the states of the run on `66f6ed9`. Section 10.6 gives the state on `9a86c0d`.

Section 8.3, item 7, is not a blocking case state. The spec 063 defects are against steps of the manual script, and DEC-50.8 records the manual passes. We recommend to fix them before the screen reader session.

GATE-I2 has no open deferral (section 4.1). Every condition of section 4.2 is Pass, Measured, Done or Deferred by DEC-50.17.

### 10.3 What waits for the decision
- DEC-37.16: packets 012 and 013 (the demo slice) count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass.
- DEC-47.13 and DEC-50.15: DEC-37.16 applies as written. So the demo slice delivery waits for Increment 2 acceptance.

### 10.4 Options that the documents allow
- A. Close the cases first. A small web packet adds the board pending indicator and the AT-136.11 measurement (items 2 and 3). David runs the screen reader session (item 1). DECs answer items 4 and 5. Then David accepts Increment 2 on a new acceptance commit with a short rerun.
- B. Record a deferral in a DEC for each open case, with the four DEC-37.2 fields: owner, reason, impact and replacement gate. Then David accepts Increment 2 with the deferrals. Each deferral is not automatic acceptance, and each replacement gate stays open.
- C. Accept Increment 2 with the open items listed. This needs a DEC that names each open case, because the C rule of 06, section 2.1, asks that every case passes.

### 10.5 Recommendation
A mix of A and B, in this order:
1. A DEC answers items 4 and 5: defer AT-137.12 to Increment 4 (DEC-50.7, option B) and accept the 422 refusal for AT-18.4.
2. A small web packet adds the board pending indicator and the AT-136.11 measurement, and fixes the focus defects of spec 063 (item 7). Then the four Fail cases and AT-136.11 can pass.
3. David runs the screen reader session (M4, the M4 repeat of M7, and M8 again). If no screen reader is available, the same DEC defers AT-31.7 and AT-136.9 with the four DEC-37.2 fields.
4. A short rerun of the changed cases on the new commit, and David confirms the `E2E` and `CI` runs (item 6).

Reason: the four Fail cases are C and built Increment 2 behaviour, so a deferral does not fit them. The other open cases need a session, a later feature or a reading of a changed rule. Option C leaves C cases without evidence, so this record does not recommend it.

### 10.6 State after the rerun on `9a86c0d` (packet 128)
Section 10.5 gave four steps. Their state on 2026-12-26:
1. Done. DEC-54 (packet 106, PR #169) answered items 4 and 5.
2. Done. Packet 105 (PR #170) added the board pending indicator and the AT-136.11 measurement, and fixed the spec 063 defects.
3. Open. No screen reader session ran after 2026-12-18.
4. Done by this rerun (section 11). The result of the `CI` and `E2E` runs on `9a86c0d` is in section 11.2.

3 of the 435 Increment 2 cases still block the rule of section 10.1:

| Group | Cases | State on `9a86c0d` | Section 11.4 item |
|---|---|---|---|
| Screen reader session | AT-31.7, AT-136.9 | Manual pending | 1 |
| Optimistic feedback measurement in the other supported browsers | AT-136.11 | Gap | 2 |

Section 11.4, item 3, is not a blocking case state. The AT-130.1 evidence is a run on an older commit, and the board paint path changed after it.

The options of section 10.4 still apply to these 3 cases:
- A. Close the cases first. David runs the screen reader session. The other browsers of AT-136.11 get a measurement.
- B. A DEC defers each open case or part with the four DEC-37.2 fields. Then David accepts Increment 2 with the deferrals.
- C. A DEC accepts Increment 2 with the open cases named.

Recommendation: A for AT-31.7 and AT-136.9, and B for the other browsers of AT-136.11:
1. David runs M4 and the M4 repeat of M7 on the demo with a screen reader, and M8 again. `docs/reviews/increment-2-manual-sessions.md` gives the steps. If no screen reader is available, a DEC defers AT-31.7 and AT-136.9 with the four DEC-37.2 fields.
2. A DEC answers section 11.4, item 2.
3. We recommend a quiet-host `make measure-at130` run on the acceptance commit before acceptance (section 11.4, item 3).
4. David accepts or does not accept Increment 2 in a later DEC. This record decides nothing.

Reason: AT-31.7 and AT-136.9 need only one short session. The Chromium samples of AT-136.11 are far below the target, but UX-01 names more browsers than the runner has. A deferral keeps that part visible with a gate.

## 11. Rerun on `9a86c0d`

### 11.1 Scope and commit
- Packet 128 reran the 9 cases of section 10.2 on `9a86c0d` (merge of PR #188), on 2026-12-26. It also checked that every other cited test still passes.
- The command `git log --merges 66f6ed9..9a86c0d` lists 29 PR merges, #161 to #189. They are packets 095, 098 to 125. Packets 105 and 106 change the state of Increment 2 cases. The others are records, tests and Increment 3 work.
- The run record, sections 2.1, 4, 5, 6.4, 6.5 and 9, gives the details. Each changed row of its section 9 starts with "Rerun on `9a86c0d`" and keeps its `66f6ed9` text.

### 11.2 Runs

| Run | Result on `9a86c0d` |
|---|---|
| `flock /dev/shm/pm-e2e.lock make e2e-dev` | 143 passed, 0 failed and 0 skipped of 143 tests, in 13.6 minutes. The 11 former `test.fixme` checks of packet 063 ran and passed |
| `UV_NO_SYNC=1 make test` | pytest 5,440 passed, 0 failed, in 26.3 minutes. Vitest 1,571 passed, 0 failed and no expected failure, in 80 files. The production build passed. "No eval or Function constructor in dist." |
| `CI` run 51923294016 | Success. Job `test` completed at 2026-12-26 09:07:49 UTC. Read with the public GitHub REST API on 2026-12-26 |
| `E2E` run 51923294090 | Success. Job `e2e` completed at 2026-12-26 08:57:30 UTC. Read with the public GitHub REST API on 2026-12-26 |

### 11.3 The 9 cases

| Case | Basis (catalogue) | State on `66f6ed9` | State on `9a86c0d` | Evidence on `9a86c0d` |
|---|---|---|---|---|
| AT-136.2 | C (KX-07, DEC-03) | Fail | Pass | `web/src/PendingFeedback.test.tsx`, row AT-136.2, with no `test.fails` mark. `web/src/BoardPending.test.tsx` on both boards (packet 105) |
| AT-136.20 | C (KX-07, DEC-03) | Fail | Pass | The same test, row AT-136.20 (drag drop) (packet 105) |
| AT-136.24 | C (KX-07, DEC-03) | Fail | Pass | The same test, row AT-136.24 (reorder) (packet 105) |
| AT-136.3 | C (UX-01) | Fail | Pass | `web/src/PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state", and the task-detail part (packet 105) |
| AT-136.11 | P (UX-01, R-051) | Gap | Gap | Partial: `e2e/tests/feedback-timing.spec.ts`, Chromium only. All 40 samples meet 100 ms. The highest sample is 32.0 ms (task-detail Save, 375 CSS pixels) |
| AT-137.12 | C (FND-01) | Gap | Deferred | DEC-54.1, with the four DEC-37.2 fields. Replacement gate: the Increment 4 packet that adds risk/issue records |
| AT-18.4 | C (AC-15) | Gap | Pass | DEC-54.2. `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` passes |
| AT-31.7 | P (UX-01, R-051) | Manual pending | Manual pending | M4 needs a screen reader. The automated checks pass, and they do not replace the session (DEC-50.8) |
| AT-136.9 | P (UX-01, R-051) | Manual pending | Manual pending | The M4 repeat of M7 needs a screen reader (DEC-50.8) |

AT-136.11 samples in milliseconds, five for each action and size. Each sample is an upper bound, the second frame after the feedback showed:

| Action | 1280 CSS pixels | Max | 375 CSS pixels | Max |
|---|---|---|---|---|
| Move to | 21.6, 27.9, 30.2, 26.5, 24.1 | 30.2 | 30.0, 22.1, 23.6, 28.1, 23.8 | 30.0 |
| Drag drop | 27.3, 28.3, 27.3, 28.8, 27.7 | 28.8 | 25.6, 26.6, 26.0, 25.6, 26.8 | 26.8 |
| Keyboard reorder | 27.3, 26.3, 26.4, 26.9, 26.8 | 27.3 | 20.8, 23.5, 17.2, 19.2, 19.8 | 23.5 |
| Task-detail Save | 22.8, 26.9, 20.8, 23.5, 29.6 | 29.6 | 26.0, 31.4, 32.0, 23.2, 26.5 | 32.0 |

### 11.4 Items for the approver

1. **AT-31.7 and AT-136.9 wait for a screen reader session.**
   - Facts: section 8.3, item 1, gives the facts on `66f6ed9`. They do not change.
   - Facts: packet 105 fixed the spec 063 defects before the session. The automated checks of M4 and M7 pass on `9a86c0d`.
   - Facts: `docs/reviews/increment-2-manual-sessions.md` now gives the demo address `https://pm-demo.tidey.com`, the start state of M4 and the accessible names of the board controls. Every control that M4 names exists on `9a86c0d`.
   - Options: A. David runs the session on the demo. B. A DEC defers both cases with the four DEC-37.2 fields.
   - Recommendation: A, with M8 again in the same session.

2. **AT-136.11 is measured in Chromium only.**
   - Facts: UX-01 (P) says: "This applies on the supported browsers and devices in 04-non-functional-and-operations." 04, section 6.2 (C), names Edge, Chrome, Firefox, Safari, Firefox ESR and mobile Safari and Chrome.
   - Facts: `feedback-timing.spec.ts` runs in Chromium at 1280 and 375 CSS pixels. Packet 105 says that the runner has Chromium only. Edge and Chrome use the Chromium engine. Firefox and Safari are not timed.
   - Facts: the catalogue lists AT-136.11 as MANUAL, "the actions and devices that UX-01 names". DEC-50.7 does not select a partial test as evidence. So the case stays Gap.
   - Options: A. A DEC states that the Chromium measurement meets AT-136.11 for Increment 2. B. A DEC defers the Firefox and Safari part with the four DEC-37.2 fields. An example gate is the browser check of the pilot fleet, in Increment 7 (DEC-47.7). C. David times the four actions by hand in Firefox and Safari, for example with the performance panel of each browser.
   - Recommendation: B. The case is P, and every Chromium sample is below a third of the target. A deferral keeps the browser part open with a gate.

3. **The AT-130.1 evidence is a run on `c9395f6`.**
   - Facts: DEC-50.18 names run `2570a4ac191e` on `c9395f6` as the acceptance evidence of AT-130.1. Packet 098 showed that `66f6ed9` has the same paint path.
   - Facts: between `c9395f6` and `9a86c0d`, 11 packets change files of the board paint path or of the live hub. Packet 105 adds the card pending state to the board. The run record, section 6.5, lists them.
   - Facts: the automated live board tests pass on `9a86c0d`. They do not measure the p95 of AT-130.
   - Options: A. Hermes runs `make measure-at130` on a quiet host on the acceptance commit. B. David accepts the run on `c9395f6`, as DEC-50.18 names it.
   - Recommendation: A. The run is short. It shows that the later board changes keep the p95 below one second.

4. **GitHub run results.**
   - Facts: section 11.2 gives `CI` run 51923294016 and `E2E` run 51923294090 on `9a86c0d`.
   - Recommendation: David confirms both results, as DEC-50.16 did for `9f15750`.

### 11.5 Counts on `9a86c0d`

| State | Child cases on `9a86c0d` | On `66f6ed9` |
|---|---|---|
| Pass | 428 | 423 |
| Fail | 0 | 4 |
| Manual pending | 2 | 2 |
| Gap | 1 | 3 |
| Deferred | 4 | 3 |
| **Increment 2 cases** | **435** | **435** |
| Out of Increment 2 | 7 | 7 |

Status of the Increment 2 parts of the 45 parent tests (section 2.2 rules):

| Status | Count on `9a86c0d` | Count on `66f6ed9` | Tests that changed |
|---|---|---|---|
| Pass | 43 | 41 | AT-137 (Gap to Pass, with AT-137.12 Deferred) and AT-18 (Gap to Pass) |
| Manual pending | 1 | 1 | none. AT-31 |
| Gap | 1 | 2 | AT-136 (Fail to Gap, because AT-136.11 is Gap) |
| Fail | 0 | 1 | |
| Total | 45 | 45 | |

Section 5, deliverable "Status control and drag": the board pending indicator exists on `9a86c0d` (packet 105). The four board pending cases pass. So the deliverable is Built on `9a86c0d`.

GATE-I2 (section 3) and the conditions of section 4 do not change. Section 11.4, item 3, gives the question about the AT-130 evidence.

## 12. Approver answers and acceptance (DEC-57)

DEC-57 (07-decision-register, section 5.36) records the answers of David Tidey of 2026-12-26. This section gives them. Sections 10 and 11 keep the run results on `9a86c0d`. (added 2026-12-26, DEC-57)

### 12.1 Answers to the items of section 11.4

1. **AT-31.7 and AT-136.9 wait for a screen reader session.**
   - Answer (2026-12-26, DEC-57.1): A. David Tidey ran M4, the M4 repeat of M7, and M8 again on 2026-12-26.
   - Place: the demo `https://pm-demo.tidey.com`. The demo runs commit `a0fbc40`.
   - Tools: Windows Narrator, the screen reader built into Windows 11, in Microsoft Edge, on Windows 11. The versions are not recorded.
   - Result: M4, the M4 repeat of M7 and M8 pass. The session found no blocking accessibility fault.
   - So AT-31.7 and AT-136.9 are Pass. AT-136.10 (M8) stays Pass.
   - Facts: `a0fbc40` (merge of PR #183, packet 118) is an ancestor of `9a86c0d`. `git log --oneline a0fbc40..9a86c0d` lists the merges of packets 120 to 125.
   - Facts: packets 120, 121, 122, 123 and 125 change test files only. Packet 124 records DEC-55 in documents and two doc tests. No screen or control that M4 or M7 uses changes between the two commits.
   - `docs/reviews/increment-2-manual-sessions.md` holds the results.

2. **AT-136.11 is measured in Chromium only.**
   - Answer (2026-12-26, DEC-57.2): B. A DEC defers the Firefox and Safari part with the four DEC-37.2 fields.
   - Owner: David Tidey.
   - Reason: the E2E runner has Chromium only. All 40 Chromium samples meet 100 ms (highest 32.0 ms), and the case is P. Edge and Chrome use the Chromium engine.
   - Impact: the four actions are not timed in Firefox and Safari for Increment 2.
   - Replacement gate: the browser check of the pilot fleet in Increment 7 (DEC-47.7).
   - AT-136.11 is Deferred, with its Chromium part measured. A deferral is not automatic acceptance (DEC-37.2).

3. **The AT-130.1 evidence is a run on `c9395f6`.**
   - Answer (2026-12-26, DEC-57.3): B. David Tidey accepts run `2570a4ac191e` on `c9395f6` as the AT-130.1 acceptance evidence, as DEC-50.18 names it.
   - No new measurement run follows. The recommendation of a quiet-host `make measure-at130` run is not selected.

4. **GitHub run results.**
   - Answer (2026-12-26, DEC-57.4): confirmed. David Tidey confirms `CI` run 51923294016 and `E2E` run 51923294090 on `9a86c0d`. Both completed with success.
   - DEC-50.16 did the same for `9f15750`.

### 12.2 Increment 2 acceptance

Answer (2026-12-26, DEC-57.5): accepted. David Tidey accepts Increment 2 on 2026-12-26 under 06, section 2.1, "Feature acceptance" (TEST-01).

- The evidence is the rerun on `9a86c0d` (section 11) and the session of DEC-57.1.
- The deferrals of the close-out are AT-137.12 (DEC-54.1) and the Firefox and Safari part of AT-136.11 (DEC-57.2). Each deferral keeps its replacement gate open.
- The earlier deferrals AT-108.33 (DEC-50.10), AT-136.8 and AT-136.29 (DEC-50.8) also keep their replacement gates.
- A deferral is not automatic acceptance (DEC-37.2).
- By DEC-37.16, packets 012 and 013 (the demo slice) now count as Increment 2 delivery.
- The steps of section 10.6 are done. Step 3 of its recommendation, the quiet-host AT-130 run, is not selected (DEC-57.3).

### 12.3 Counts after DEC-57

The counts come from the case states of the run record, section 9, with the answers of DEC-57.1 and DEC-57.2.

| State | Child cases after DEC-57 | On `9a86c0d` (section 11.5) |
|---|---|---|
| Pass | 430 | 428 |
| Fail | 0 | 0 |
| Manual pending | 0 | 2 |
| Gap | 0 | 1 |
| Deferred | 5 | 4 |
| **Increment 2 cases** | **435** | **435** |
| Out of Increment 2 | 7 | 7 |

- AT-31.7 and AT-136.9 change from Manual pending to Pass (DEC-57.1).
- AT-136.11 changes from Gap to Deferred (DEC-57.2).
- The 5 Deferred cases are AT-108.33, AT-136.8, AT-136.29, AT-137.12 and AT-136.11. Each has the four DEC-37.2 fields.

Status of the Increment 2 parts of the 45 parent tests (section 2.2 rules):

| Status | Count after DEC-57 | Count on `9a86c0d` | Tests that changed |
|---|---|---|---|
| Pass | 45 | 43 | AT-31 (Manual pending to Pass) and AT-136 (Gap to Pass, with AT-136.8, AT-136.11 and AT-136.29 Deferred) |
| Manual pending | 0 | 1 | |
| Gap | 0 | 1 | |
| Fail | 0 | 0 | |
| Total | 45 | 45 | |

No Increment 2 case is Fail, Manual pending or Gap. DEC-57.5 accepts Increment 2 with the 5 Deferred cases. GATE-I2 (section 3) and the conditions of section 4 do not change.
