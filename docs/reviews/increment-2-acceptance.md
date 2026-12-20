# Increment 2 acceptance check and GATE-I2 review record

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-acceptance.md` |
| **Date** | 2026-12-17 (first version 2026-12-11) |
| **Acceptance commit** | `9f15750` (merge of PR #111, packet 056) |
| **Status** | Evidence for the approver. This record decides nothing |
| **Approver** | David Tidey (DEC-37.1) |
| **Run record** | `docs/reviews/increment-2-catalogue-run.md` (packet 060) |

## 1. Purpose, scope and status

David Tidey asked for the Increment 2 acceptance check and the GATE-I2 review on 2026-12-11. The first version of this record described main at `6d66c84`. DEC-47 answered its 15 items. Packet 060 updates the record to the acceptance commit `9f15750` (2026-12-17).

- It shows the state of GATE-I2 and GATE-I2.P.
- It shows the state of each approved deferral that is due at Increment 2 acceptance.
- It shows the state of each Increment 2 deliverable and of each acceptance test with an Increment 2 part.
- It marks each gap of the first version as closed, open or moved.
- It lists the current items for the approver.

This record decides nothing. It changes no requirement, marker, decision, test result or replacement gate. Packet 061 records the answers of the approver as DEC-49.

A gap in this record is a fact about main. It is not a defect of this record. The text of the first version is in git at commit `8c54947`.

### 1.1 Sources

- 06-delivery-and-acceptance: sections 2.1, 2.3 (Increment 2 row) and 2.4, the index in section 5.2 and the test bodies.
- 03-access-control: sections 2.5, 2.8 and 2.9 (AC-27, AC-28, AC-29) and the tests in section 5.
- `docs/reviews/gate-i2-evidence.md`: sections 3, 3.1 and 4.
- 07-decision-register: DEC-36, DEC-37, DEC-42, DEC-44 to DEC-48.
- `docs/acceptance/increment-2-catalogue.md` (packet 050) and its run on `9f15750`, `docs/reviews/increment-2-catalogue-run.md` (packet 060).
- `docs/reviews/live-acceptance-measurement.md` (packets 033, 053, 055 and 056).
- The specs, test plans and PR drafts of packets 028 to 057.

### 1.2 Packets merged after the first version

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

Packets 058 (CI reliability) and 059 (live follow-ups) are open PRs. They are not on the acceptance commit. Section 7.3 says which evidence they touch.

## 2. How to read this record

### 2.1 Evidence

- "Evidence" means a test on main at `9f15750` that passed in the run of packet 060, or a record that the row names.
- The run record gives the state of each atomic child case: Pass, Fail, Manual pending, Gap or Deferred. A pytest reference has the form `file::test`. A Vitest or Playwright reference gives the file and the test title in quotes.
- A Playwright case passes with `E2E` run 50048800750 on `9f15750` (DEC-47.11). Packet 060 also ran `make e2e-dev` on the commit.
- A deferral does not supply evidence. A deferral is not automatic acceptance (DEC-37.2).

### 2.2 Status values

Each acceptance test, deferral and condition has exactly one status:

| Status | Meaning in this record |
|---|---|
| Pass | Every Increment 2 child case of the item is Pass |
| Manual pending | Every child case is Pass or Manual pending, and at least one is Manual pending |
| Gap | At least one child case is Gap, and none is Fail |
| Fail | At least one child case is Fail |

Each deliverable in section 5 has one of three values: Built, Partly built or Not built.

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
- 8 deferrals are due at Increment 2 acceptance. Section 4.1 gives their state on `9f15750`. DEC-47.2 revised the R-009 gate.
- The documents therefore treat GATE-I2 as passed for the start of Increment 2. The deferred evidence is part of Increment 2 acceptance.

### 3.3 Feature acceptance rule

06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14): "An increment is accepted when every atomic child case mapped to it passes." The run of the atomic catalogue on `9f15750` gives these totals:

| State | Child cases | After the manual results (DEC-50.8) |
|---|---|---|
| Pass | 321 | 326 |
| Fail | 1 | 1 |
| Manual pending | 9 | 2 |
| Gap | 111 | 111 |
| Deferred | 0 | 2 |
| Total | 442 | 442 |

David ran the manual sessions on 2026-12-18 on `8eb6ac7` (DEC-50.8). That commit holds `9f15750` and the merges of packets 058, 059 and 060. The last column applies these results:
- Pass: AT-31.1, AT-31.2, AT-31.4, AT-136.1 and AT-136.10.
- Manual pending: AT-31.7 and AT-136.9. No screen reader was available.
- Deferred: AT-136.8 and AT-136.29, with the four DEC-37.2 fields (DEC-50.8).

The rule is not met yet:

- AT-130.1 failed in the first AT-130 run on `9f15750` and passed in the rerun (section 8, item 13).
- AT-31.7 and AT-136.9 wait for a session with a screen reader.
- The Gap cases wait for a test packet or a decision (section 8).

## 4. Deferrals due at Increment 2 acceptance

### 4.1 Deferrals of the gate record, section 3.1

| Finding | Increment 2 part | Evidence on `9f15750` | Status | Closing packet |
|---|---|---|---|---|
| R-001 (DEC-37.13, DEC-45.15) | The project-board and task-page part of AT-100 | AT-100: 2 Pass, 1 Gap. AT-100.2 is Gap: `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` leaves `detail_revision` out of the refetch comparison | Gap | 028 (PR #81). The gap has no packet |
| R-005 (DEC-37.12, DEC-45.15) | The viewer and project-board parts of AT-92 | AT-92: 11 Pass, 2 Gap. Gap: AT-92.8 (a project board reorder that names a hidden neighbour) and AT-92.12 (the reload holds no hidden card, position or count) | Gap | 028 (PR #81). The two gaps have no packet |
| R-008 (DEC-37.8, DEC-47.1) | AT-105 must pass | AT-105.1 to AT-105.4 Pass | Pass | 043 (PR #80) |
| R-009 (DEC-37.9, revised by DEC-47.2) | The project-link move scenario of AT-106 | AT-106: 10 Pass, 2 Gap. AT-106.7 and AT-106.12 wait for catalogue question Q6 | Gap | 043 (PR #80). Q6 is open |
| R-014 (DEC-37.11, DEC-45.15) | The Increment 2 part of AT-107 | AT-107: 2 Pass, 7 Gap. The tests cover one tab or one connection. AT-107.1 to AT-107.4, AT-107.6 and AT-107.9 need two tabs during the access loss. AT-107.8 needs two connections of one user | Gap | 029 (PR #91). The seven gaps have no packet |
| N-002 (DEC-37.13, DEC-45.15) | The lock-order tests for column and task rows | `api/tests/test_lock_order_board.py::test_move`, `api/tests/test_lock_order_board.py::test_team_change`, `api/tests/test_lock_order_concurrency.py::test_opposite_moves_across_two_columns`, `api/tests/test_lock_order_concurrency.py::test_adversarial_opposite_column_order_deadlocks` passed | Pass | 035 (PR #72) |
| N-005 (DEC-37.12, DEC-45.15) | AT-65 and AT-90 show no replay after a reconnect | AT-90: 2 Pass, 3 Gap. AT-90.3 reconnects with access intact. AT-90.4 has a board test only. AT-90.5 checks the 404 status, not the body. AT-65: 7 Pass, 2 Gap. AT-65.9 uses a stubbed reconnect. AT-65.6 (no presence indicator) is not a replay case | Gap | 028 (PR #81), 029 (PR #91), 030 (PR #92). The gaps have no packet |
| N-017 (DEC-37.13) | AT-108 | AT-108: 23 Pass, 17 Gap. Nine gaps are the purge before the first frame or render: AT-108.19, AT-108.21, AT-108.24 and AT-108.35 to AT-108.40. AT-108.1 checks tab one after the signed-out view only. AT-108.5 and AT-108.6 miss one scenario. AT-108.12, AT-108.22, AT-108.23, AT-108.33 (PM-34 A) and AT-108.34 are Gap too | Gap | 029 (PR #91) and 034 (PR #71). Section 8, item 4 |

Not due at Increment 2 acceptance: R-002 (DEC-45.15, build-plan condition 3).

| Status | Count | Findings |
|---|---|---|
| Pass | 2 | R-008, N-002 |
| Gap | 6 | R-001, R-005, R-009, R-014, N-005, N-017 |
| Not built | 0 | |
| Total | 8 | |

The first version counted 1 Pass, 2 Partial and 5 Not built.

### 4.2 Other conditions before Increment 2 acceptance

| Condition | Source | Evidence on `9f15750` | Status | Closing packet |
|---|---|---|---|---|
| AT-102 still runs in Increment 2 | DEC-37.14 | AT-102: 4 Pass, 7 Gap. AT-102.1, AT-102.4, AT-102.8 and AT-102.11 have partial evidence. AT-102.7, AT-102.9 and AT-102.10 start the 5-second clock after the HTTP answer of the revocation, not at the commit | Gap | 028 (PR #81). The seven gaps have no packet |
| Outbox lock wait at the FIX-02 workload | DEC-37.10 | Measured on a throwaway PostgreSQL 17.12 container (PM-129 A). Highest p95 7.9 ms, below the 50 ms review trigger (live measurement record, section 4.2). The run on the central instance stays open (section 8, item 12) | Measured on a test container. Central instance open | 033 (PR #106), 046 (PR #84) |
| Access-change wait at the workload | DEC-37.15 | Measured (live measurement record, sections 5.2 and 15). DEC-37.15 sets no threshold | Measured | 033 (PR #106) |
| Every protected write uses the helper, with an inventory test | DEC-37.9 | `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`, `api/tests/test_write_inventory.py::test_adversarial_write_without_helper_detected` passed | Pass | 018 |
| Condition 1, late notifications | DEC-45, build-plan condition 1 | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff`, `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` passed. AT-64.13 Pass | Pass | 031 (PR #75), 032 (PR #93) |
| Condition 2, purge invalidation on a connected client | DEC-45 condition 2, moved by DEC-47.15 | Two partial checks: the server test `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` with a live client, and the Vitest case "the purge invalidation removes the purged row from the open inbox" with an injected frame. No browser end-to-end case runs the purge. PM-126 A accepts this gap for packet 032 only, and a later test-harness packet adds it (spec 032, "Follow-ups"). AT-64.8 and AT-64.10 are Gap | Open | 028 (PR #81) and 032 (PR #93) for the partial checks. Section 8, item 14 |
| Condition 4, the operational-task part of AT-86 | DEC-45, build-plan condition 4 | AT-86.1 to AT-86.3 Pass | Pass | 028 (PR #81) |
| R-038 live workload test, reconnect burst | DEC-45.12, PM-131 B | Pass after packets 053, 055 and 056 (live measurement record, section 15.7). The write response p95 stays over one second in the burst cases. The tool gives it no verdict | Pass | 053 (PR #108), 055 (PR #109), 056 (PR #111) |

## 5. Increment 2 deliverables

The deliverables come from the Increment 2 row of 06, section 2.3, and from section 2.4.

| Deliverable (06 text) | Status | Packets and PRs | Note |
|---|---|---|---|
| Project/task creation | Built | 012 (#37), 013 (#39), 045 (#82) | Packet 045 adds the KX-06 assignees and notes before save (DEC-47.16) |
| Project board | Built | 012, 013, 017 | |
| Task detail | Built | 019 (#56), 024 (#59) | The KX-07 usable position comes in Increment 3 (DEC-47.17) |
| Status control and drag | Built | 012, 013, 017, 044 (#83) | Packet 044 adds the drag to another column with a drop position (DEC-47.3) |
| Stable ordering | Built | 017 (#51) | |
| Selected board filters | Built | 024 (#59) | |
| Selected search/My tasks basics | Built | 024 (#59), 037 (#66) | |
| Canonical permission checks | Built | 012, 019, 024, 036, 037, 039, 043 | |
| Concurrency feedback | Built | 012, 013, 019, 030 | |
| Assignment notifications | Built | 019, 031 (#75), 032 (#93) | |
| Activity for the task actions of this increment | Built | 012, 019, 043 | |
| Live board (RT-01, RT-02, RT-07) | Built | 026, 027, 028 (#81), 029 (#91) | |
| Live task detail | Built | 030 (#92) | |
| Open-editor change notice (RT-03) | Built | 030 (#92) | |
| Live notifications with the polling fallback (RT-04) | Built | 032 (#93) | |
| Live traffic excluded from the idle clock (RT-05) | Built | 027, 029, 032 | AT-66.2 (event frames and the idle clock) has no test |
| Live-event access checks (AC-27) | Built | 026, 027, 028, 053, 055, 056 | |
| Administration screens | Built | 018 (#53) | |
| Create project and task, move it, reload persistence | Built | 012, 013 | |
| Use keyboard/narrow view | Built | 013, 017, 024, 047 (#85) | The manual sessions M1 to M3 passed on `8eb6ac7` on 2026-12-18. M4 stays Manual pending (DEC-50.8) |
| Deny unauthorized direct requests | Built | 012, 017, 019, 024, 031, 037, 043 | |
| A second user sees the move within about 1 second without refresh | Built. Measurement failed once | 028, 029, 033 (#106) | AT-130.1 is Fail: p95 1,171.8 ms in the first run on `9f15750`, 862.2 ms in the rerun (section 8, item 13) |
| Run the atomic I2 catalogue | Run on `9f15750` | 050 (#87), 060 | The run record holds the result |
| Manual card order with drag and non-drag reorder (KX-04, KX-10) | Built | 017, 044 | |
| Board Sort by on standard fields (KX-11) | Built | 017 | |
| Display IDs on cards and in search (KX-02, FND-01) | Built | 012, 013, 037 | |
| Start-up catch-up: export file expiry (C, JOB-03) | Moved to Increment 6 | DEC-47.5 | |
| Start-up catch-up: outbox and session purge (P, OPS-01 note) | Built | 026, 027 | |
| Section 2.4 slice without its live part | Built | 012, 013 | DEC-36 |
| Section 2.4 live part | Built. Measurement failed once | 028, 029, 033 | AT-130.1 (section 8, item 13) |

## 6. Acceptance tests with an Increment 2 part

### 6.1 Results for the Increment 2 parts of the parent tests

The counts come from the run record. They cover the Increment 2 child cases only. TEST-01 reports a parent as passed only when all its child cases pass. So the full parent verdict stays pending until the parts of later increments run.

The AT-31 and AT-136 rows include the manual results of 2026-12-18 (DEC-50.8). The run record keeps the state of each case on `9f15750`.

| AT | Pass | Manual pending | Gap | Fail | Status of the Increment 2 part | Open Increment 2 cases |
|---|---|---|---|---|---|---|
| AT-01 | 5 | 0 | 2 | 0 | Gap | AT-01.7, AT-01.3 |
| AT-05 | 8 | 0 | 0 | 0 | Pass | none |
| AT-06 | 3 | 0 | 0 | 0 | Pass | none |
| AT-07 | 8 | 0 | 1 | 0 | Gap | AT-07.6 |
| AT-13 | 4 | 0 | 0 | 0 | Pass | none |
| AT-28 | 8 | 0 | 3 | 0 | Gap | AT-28.1, AT-28.7, AT-28.3 |
| AT-31 | 8 | 1 | 0 | 0 | Manual pending | AT-31.7 |
| AT-37 | 10 | 0 | 1 | 0 | Gap | AT-37.4 |
| AT-62 | 14 | 0 | 6 | 0 | Gap | AT-62.2, AT-62.4, AT-62.18, AT-62.10, AT-62.17, AT-62.13 |
| AT-63 | 7 | 0 | 0 | 0 | Pass | none |
| AT-64 | 11 | 0 | 2 | 0 | Gap | AT-64.8, AT-64.10 |
| AT-65 | 7 | 0 | 2 | 0 | Gap | AT-65.9, AT-65.6 |
| AT-66 | 6 | 0 | 1 | 0 | Gap | AT-66.2 |
| AT-95 | 10 | 0 | 4 | 0 | Gap | AT-95.2, AT-95.12, AT-95.13, AT-95.14 |
| AT-96 | 10 | 0 | 3 | 0 | Gap | AT-96.1, AT-96.11, AT-96.5 |
| AT-97 | 10 | 0 | 3 | 0 | Gap | AT-97.1, AT-97.2, AT-97.11 |
| AT-98 | 12 | 0 | 3 | 0 | Gap | AT-98.5, AT-98.11, AT-98.13 |
| AT-130 | 10 | 0 | 3 | 1 | Fail | AT-130.1, AT-130.11, AT-130.12, AT-130.13 |
| AT-133 | 3 | 0 | 3 | 0 | Gap | AT-133.2, AT-133.4, AT-133.6 |
| AT-136 | 16 | 1 | 10 | 0 | Gap | AT-136.2, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25, AT-136.28, AT-136.3, AT-136.9, AT-136.11. Deferred (DEC-50.8): AT-136.8, AT-136.29 |
| AT-137 | 11 | 0 | 2 | 0 | Gap | AT-137.12, AT-137.9 |
| AT-139 | 7 | 0 | 0 | 0 | Pass | none |
| AT-15 | 5 | 0 | 2 | 0 | Gap | AT-15.3, AT-15.6 |
| AT-16 | 7 | 0 | 0 | 0 | Pass | none |
| AT-17 | 5 | 0 | 0 | 0 | Pass | none |
| AT-18 | 6 | 0 | 0 | 0 | Pass | none |
| AT-22 | 1 | 0 | 4 | 0 | Gap | AT-22.2, AT-22.3, AT-22.4, AT-22.5 |
| AT-24 | 9 | 0 | 0 | 0 | Pass | none |
| AT-38 | 9 | 0 | 2 | 0 | Gap | AT-38.11, AT-38.7 |
| AT-39 | 5 | 0 | 0 | 0 | Pass | none |
| AT-41 | 10 | 0 | 1 | 0 | Gap | AT-41.4 |
| AT-83 | 3 | 0 | 0 | 0 | Pass | none |
| AT-86 | 3 | 0 | 0 | 0 | Pass | none |
| AT-88 | 3 | 0 | 6 | 0 | Gap | AT-88.2, AT-88.3, AT-88.4, AT-88.8, AT-88.9, AT-88.5 |
| AT-89 | 5 | 0 | 3 | 0 | Gap | AT-89.2, AT-89.6, AT-89.8 |
| AT-90 | 2 | 0 | 3 | 0 | Gap | AT-90.5, AT-90.3, AT-90.4 |
| AT-92 | 11 | 0 | 2 | 0 | Gap | AT-92.12, AT-92.8 |
| AT-100 | 2 | 0 | 1 | 0 | Gap | AT-100.2 |
| AT-102 | 4 | 0 | 7 | 0 | Gap | AT-102.1, AT-102.11, AT-102.4, AT-102.7, AT-102.8, AT-102.9, AT-102.10 |
| AT-105 | 4 | 0 | 0 | 0 | Pass | none |
| AT-106 | 10 | 0 | 2 | 0 | Gap | AT-106.7, AT-106.12 |
| AT-107 | 2 | 0 | 7 | 0 | Gap | AT-107.1, AT-107.6, AT-107.8, AT-107.2, AT-107.9, AT-107.3, AT-107.4 |
| AT-108 | 23 | 0 | 17 | 0 | Gap | AT-108.1, AT-108.19, AT-108.21, AT-108.22, AT-108.23, AT-108.24, AT-108.35, AT-108.36, AT-108.37, AT-108.38, AT-108.39, AT-108.40, AT-108.34, AT-108.33, AT-108.5, AT-108.6, AT-108.12 |
| AT-110 | 5 | 0 | 1 | 0 | Gap | AT-110.5 |
| AT-111 | 4 | 0 | 4 | 0 | Gap | AT-111.2, AT-111.6, AT-111.7, AT-111.8 |

### 6.2 Counts for the Increment 2 parts

| Status of the Increment 2 part | Tests |
|---|---|
| Pass (13) | AT-05, AT-06, AT-13, AT-63, AT-139, AT-16, AT-17, AT-18, AT-24, AT-39, AT-83, AT-86, AT-105 |
| Manual pending (1) | AT-31 |
| Gap (15 of 06) | AT-01, AT-07, AT-28, AT-37, AT-62, AT-64, AT-65, AT-66, AT-95, AT-96, AT-97, AT-98, AT-133, AT-136, AT-137 |
| Gap (15 of 03) | AT-15, AT-22, AT-38, AT-41, AT-88, AT-89, AT-90, AT-92, AT-100, AT-102, AT-106, AT-107, AT-108, AT-110, AT-111 |
| Fail (1) | AT-130 |
| Total (45) | |

The first version counted 8 Pass, 20 Partial and 16 Not built among 44 tests. The catalogue added AT-22.

### 6.3 Parts that a decision moves to a later increment

These parts give no Increment 2 case. The catalogue, section 10, lists each one with its source. The main decisions are:

- DEC-47.4: the AT-06 team board, in Increment 3.
- DEC-47.5: the export parts of AT-130 and AT-133, in Increment 6.
- DEC-47.7: the AT-31 screen sizes and WCAG 2.2 evaluation, final in Increment 7.
- DEC-47.2: the AT-106 bulk team change (Increment 3) and RAG change (Increment 4).
- DEC-47.17: the KX-07 usable position, in Increment 3.
- DEC-45.15: the team board parts of AT-92, AT-100 and AT-107, and AT-101 and AT-104.
- The 06 index: the team board, project page, archive, comment and CSV parts.

## 7. Gaps and the remaining build plan

### 7.1 Build-plan order

Every packet of spec 025, "Build plan", and of DEC-47.18 merged. No build packet is left before Increment 2 acceptance.

### 7.2 Gaps of the first version

Each row has one of three states. Closed: the packet and PR close every case of the gap. Open: at least one case is Gap, Fail or Manual pending. Moved: a decision places the work in a later increment.

| Closing packet in the first version | Gap | State on `9f15750` |
|---|---|---|
| 028 | AT-83, AT-86, AT-88 and AT-90 server parts, AT-100, AT-92, AT-102, AT-89 event frames, condition 2 | Open. Packet 028 (PR #81) built the subscriptions. AT-83 and AT-86 Pass. Remaining: AT-100.2, AT-90.5, AT-88.2 to AT-88.5, AT-88.8, AT-88.9, AT-89.2, AT-89.6, AT-89.8, AT-92.8 and AT-92.12. Also AT-102.1, AT-102.4, AT-102.7 to AT-102.11 and condition 2 (section 4.2) |
| 028 | The order after a `LISTEN` reconnect (spec 027, "Follow-ups") | Closed (028, PR #81, spec 028, "Order after a `LISTEN` reconnect") |
| 029 | The board parts of AT-62 and AT-65. The client parts of AT-66 and AT-90. The AT-96 live bullet, AT-107, the AT-108 live parts and N-005. The AT-31 live announcements and the section 2.4 live part | Open. Packet 029 (PR #91) built the live board. Remaining: AT-62.2, AT-62.4, AT-62.10, AT-62.13, AT-62.17, AT-62.18, AT-65.6, AT-66.2, AT-90.3 and AT-90.4. Also AT-107.1 to AT-107.4, AT-107.6, AT-107.8, AT-107.9, the AT-108 gaps of section 4.1 and AT-130.1 (Fail) |
| 029 | AT-132 (RT-07 part) | Moved (06 index, TEST-01, Increment 7) |
| 030 | Live task detail: AT-63, AT-62 and AT-65 task detail parts | Open. Packet 030 (PR #92) built the live task page. AT-63 Pass. Remaining: AT-65.9, because the cited Vitest reconnect is stubbed, not a real save during a disconnect |
| 032 | AT-64 assignment part, AT-66 polling part, condition 2 | Open. Packet 032 (PR #93) built live notifications and polling. AT-64.8 and AT-64.10 are Gap: the browser end-to-end purge check is missing (section 8, item 14) |
| 033 | AT-130, the AT-31 and AT-136 manual sessions, the outbox lock wait, the access-change wait, the hand-off bounds | Open. Packet 033 (PR #106) delivered the measurement tools and the record `docs/reviews/live-acceptance-measurement.md`. Remaining: AT-130.1 (Fail, section 8, item 13), M4 and M7 (Manual pending), M6 and M9 (deferred, DEC-50.8), AT-130.11 to AT-130.13 (Q3) and the central instance run (section 8, item 12) |
| No packet planned | The project-link change: AT-17, AT-18, AT-105, the AT-106 project-link scenario, AT-95 bullet 6 and AT-98 | Open. Packet 043 (PR #80) built the change. AT-17, AT-18 and AT-105 Pass. Remaining: AT-106.7 and AT-106.12 (Q6) |
| No packet planned | The AT-106 bulk team change and RAG scenarios | Moved (DEC-47.2, Increments 3 and 4) |
| No packet planned | A drag to another column with a drop position | Closed (044, PR #83) |
| No packet planned | Tests for built behaviour of DEC-47.6 | Closed (049, PR #88). AT-05.4, AT-07.2, AT-95.8, AT-96.10, AT-98.3, AT-139.3, AT-139.6 and AT-139.7 Pass |
| No packet planned | The other "not run" bullets: keyboard activation alone (AT-31, AT-96), AT-137 cursor content, AT-110 rerun, AT-111 audit, AT-38 and AT-41 viewer task read, AT-15 two routes | Open. AT-96.1, AT-137.9, AT-110.5, AT-111.2, AT-111.7, AT-38.7, AT-41.4, AT-15.3 and AT-15.6 are Gap. DEC-47 plans no packet for them. AT-31 keyboard activation is in manual session M1 |
| No packet planned | AT-06 on a team board | Moved (DEC-47.4, Increment 3) |
| No packet planned | AT-133 export file expiry and the AT-130 export bullet | Moved (DEC-47.5, Increment 6) |
| No packet planned | AT-136 UX-01 checklist record | Open. DEC-47.7 plans it in the packet 033 record. M5 and M8 passed on `8eb6ac7` on 2026-12-18 (DEC-50.8). Remaining: M7 is Manual pending. M6 and M9 are deferred (DEC-50.8). AT-136.2, AT-136.3, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25 and AT-136.28 are Gap |
| No packet planned | The KX-09 column selector | Closed. Packet 047 (PR #85) built it. AT-31.3 and AT-31.8 Pass on `9f15750`. Manual session M3 (AT-31.4) passed on `8eb6ac7` on 2026-12-18 (DEC-50.8) |
| No packet planned | AT-31 screen sizes and WCAG 2.2 evaluation | Moved (DEC-47.7, Increment 7). Section 8, item 9 |
| No packet planned | KX-06 in the task create form | Closed (045, PR #82) |
| No packet planned | KX-07 usable position | Moved (DEC-47.17, Increment 3) |
| Packet not numbered | AT-108 shared storage after a sign-in in a new tab (PM-34 A), the failed purge (PM-37 A) | Open. AT-108.33 is Gap. PM-37 A (David, 2026-12-09): when a storage or Cache Storage delete fails, the page stays on "Loading." for good. It fails closed and shows no content (test plan 034, "Known gaps", spec 034, "Open risks"). A web packet handles it. No packet has a number. The failed purge is not a catalogue case |
| Spec 029, "Risks and open items" | A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change | Open. This is a separate item from PM-37 A. It is not a catalogue case. No packet has a number |
| No packet planned | The FIX-02 scale profile | Closed (046, PR #84) |
| No packet planned | The atomic I2 catalogue | Closed (050, PR #87). Packet 060 runs it. Section 3.3 gives the results |

### 7.3 Parallel packets that are not on the acceptance commit

- Packet 058 (CI reliability: the operator scale command, the timing tests and spec 056 AC11). It can change the timing tests that the AT-89 and AT-102 cases cite. It changes no case state on `9f15750`.
- Packet 059 (live follow-ups: `pm.live`, the burst tool, the Follow-ups of specs 055 and 056). It changes no case state on `9f15750`. After it merges, the live cases (AT-62 to AT-66, AT-83 to AT-108 live parts and AT-130) need a rerun on a new acceptance commit.

## 8. Items for the approver

Each item gives the facts, the options that the documents contain and a recommendation. This record does not answer the items. A deferral needs an owner, reason, impact and replacement gate (DEC-37.2).

Items of the first version that DEC-47 answered. The last column gives the state of the work, with the three states of section 7.2:

| Item | Subject | Answer and state of the work |
|---|---|---|
| 1 | Project-link packet | DEC-47.1. Open: packet 043 (PR #80) built it, and AT-106.7 and AT-106.12 wait for Q6 (item 1) |
| 2 | R-009 gate and DEC-45.15 | DEC-47.2. Open: Q6 of the catalogue (item 1) |
| 3 | Drag to another column | DEC-47.3. Closed (044, PR #83) |
| 4 | AT-06 index entry | DEC-47.4. Moved (Increment 3) |
| 5 | Export parts of AT-133 and AT-130 | DEC-47.5. Moved (Increment 6) |
| 6 | Tests for built behaviour | DEC-47.6. Closed (049, PR #88) |
| 7 | UX-01 checklist and AT-31 | DEC-47.7, DEC-47.8. Open: packets 033 (PR #106) and 047 (PR #85) merged. The manual results of 2026-12-18 on `8eb6ac7` (DEC-50.8): 5 cases Pass, 2 Manual pending (AT-31.7, AT-136.9) and 2 Deferred (AT-136.8, AT-136.29) (item 3) |
| 8 | FIX-02 scale profile | DEC-47.9. Closed (046, PR #84) |
| 9 | Atomic I2 catalogue | DEC-47.10. Closed (050, PR #87). Packet 060 runs it |
| 10 | Playwright results as evidence | DEC-47.11. Closed (decision). Item 11 gives the run that this record did not read |
| 11 | One large frame in its own transaction | DEC-47.12. Closed (033, PR #106, live measurement record, section 5.2) |
| 12 | Demo slice and Increment 2 delivery | DEC-47.13. Open: DEC-37.16 waits for the acceptance tests (item 10) |
| 13 | Order of the remaining work | DEC-47.14. Closed: every packet merged |
| 14 | Connected-client test of condition 2 | DEC-47.15. Open: the browser end-to-end check is missing (item 14) |
| 15 | KX-06 and KX-07 | DEC-47.16: Closed (045, PR #82). DEC-47.17: Moved (Increment 3) |

Current items:

1. **The six questions of the catalogue are open.**
   - Facts: the catalogue, section 14, asks Q1 to Q6. No DEC answers them. Nine Gap cases wait for them: AT-130.11 to AT-130.13 (Q3), AT-95.12 to AT-95.14 (Q4), AT-111.8 (Q5), AT-106.7 and AT-106.12 (Q6).
   - Facts: Q1 asks for the planned increment of the 03 tests. Q2 asks if the access and demo fixtures replace FIX-01 for Increment 2.
   - Options: the options of each question in the catalogue, section 14.
   - Recommendation: the recommendations of the catalogue. Q1 A, Q2 A, Q3 A, Q4 A, Q5 A and Q6 B.
   - Answer (2026-12-20, DEC-50.1 to DEC-50.6): Q1 A, Q2 A, Q3 A, Q4 A, Q5 A and Q6 B. The catalogue, section 14, gives the option words.
2. **Gap cases of built behaviour without a packet.**
   - Facts: the run has 111 Gap cases. Nine wait for item 1. One is the PM-34 A case (item 5). Nine are AT-108 before-render cases (item 4).
   - Facts: the others have a partial test or no test, for example AT-01.3, AT-28.1, AT-62.2, AT-88.2, AT-89.2, AT-102.1, AT-107.8 and AT-133.2. The run record, section 5, lists them.
   - Facts: several gaps need a second tab or connection (AT-107, AT-108.12), or a held server answer for the saved message (AT-136.13, AT-136.16, AT-136.21, AT-136.25).
   - Facts: DEC-47 plans no packet for them. DEC-47, "Not changed by DEC-47", names keyboard activation alone and the AT-137 cursor content.
   - Options: A. a test-only packet adds the missing tests, as packet 049 did. B. a DEC defers named cases with the four DEC-37.2 fields. C. a DEC accepts a partial test as evidence for named cases.
   - Recommendation: A for the API and web cases. B only for a case that needs a feature of a later increment.
   - Answer (2026-12-20, DEC-50.7): A for the API and web cases: a test-only packet adds the missing tests, as packet 049 did. B only for a case that needs a feature of a later increment.
3. **The manual sessions are not run.**
   - Facts: nine cases are Manual pending: AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29.
   - Facts: `docs/reviews/increment-2-manual-sessions.md` holds the script. M6 and M9 need first-time Contributors as participants (P).
   - Options: A. David runs M1 to M5, M7 and M8 on the demo stack, and a moderated session runs M6 and M9. B. a DEC defers the P items M6 and M9 with the four DEC-37.2 fields.
   - Recommendation: A for the C items (M1, M2, M3 and M5). A or B for the P items, by the availability of participants.
   - Answer (2026-12-20, DEC-50.8): A for M1, M2, M3, M5 and M8. B for M6 and M9: a DEC defers them with the four DEC-37.2 fields. The results of 2026-12-18 are in `docs/reviews/increment-2-manual-sessions.md`, "Results".
4. **Catalogue open item 11: the AT-108 before-render cases.**
   - Facts: open item 11 says that the strict before-render cases of AT-108 become gaps if packet 029 does not take them.
   - Facts: packet 029 took the strict frame check without focus. AT-108.7, AT-108.8, AT-108.15, AT-108.20 and AT-108.25 to AT-108.27 Pass. The strict frame check found none of the values of A that it watched. AT-108.23 is Gap, because the frame check leaves out the board filter "page list" of A. AT-108.22 is Gap, because the test seeds no Cache Storage entry of A.
   - Facts: the tests check the history state and the storage after the signed-out view, not before the first frame or render. AT-108.19, AT-108.21, AT-108.24 and AT-108.35 to AT-108.40 are Gap.
   - Facts: headless Chromium shows every tab as visible and fires no `visibilitychange` (test plan 034).
   - Options: A. a test packet records the history state and the storage at the first frame of each background tab. B. a DEC accepts the strict frame check as the evidence for these cases. C. a DEC defers them with the four DEC-37.2 fields.
   - Facts: AT-108.1 asks that tab one clears the signed-in state before it renders. The two-tab test checks the history state and the storage of tab one after the signed-out view shows. A clean first frame alone does not show when the storage cleared.
   - Options for AT-108.1: D. a test that observes the storage of tab one before its first render after the sign-out. E. a DEC defers AT-108.1 with the four DEC-37.2 fields.
   - Facts: options B, C and E each need a DEC by David.
   - Recommendation: A and D, in one test packet. AC-29 is C, and stored data at rest is a separate exposure from a shown frame. B or E only if a test cannot observe the storage at the first frame.
   - Answer (2026-12-20, DEC-50.9): A and D, in one test packet. The packet records the history state and the storage at the first frame of each background tab. It also observes the storage of tab one before its first render after the sign-out (AT-108.1).
5. **The shared storage after a sign-in in a new tab (PM-34 A).**
   - Facts: AT-108.33 is Gap. PM-34 A accepted this "for now" on 2026-12-09. The first packet that stores data in the browser adds the purge (test plan 034).
   - Facts: PM-34 A is not a DEC. It names no increment. AT-108 is C.
   - Options: A. a DEC defers AT-108.33 with the four DEC-37.2 fields, to the first packet that stores shared data. B. a test packet shows that no shared entry exists after the sign-in.
   - Recommendation: A. The case has no input on main, because the application stores no shared data.
   - Answer (2026-12-20, DEC-50.10): A. A DEC defers AT-108.33 with the four DEC-37.2 fields, to the first packet that stores shared data in the browser.
6. **`run_notification_purge()` is not used.**
   - Facts: `api/src/pm/modules/notifications/purge.py:83` defines `run_notification_purge()`. The hourly timer calls `_run_purge(..., purge_notifications)` since packet 027 (`api/src/pm/live/purge.py:72`).
   - Facts: only `api/tests/test_notification_purge.py:130` calls the function. `log/changelog-2026-12-11.md` records that it stays. Spec 031, line 136, still says that the timer calls it.
   - Options: A. a small code packet removes the function and its test. B. keep the function and correct spec 031 in a docs pass.
   - Recommendation: A. The test proves a path that production does not use.
   - Answer (2026-12-20, DEC-50.11): A. A small code packet removes `run_notification_purge()` and its test.
7. **ADR-0009 says "every 5 seconds". The code runs the session check every 3 seconds.**
   - Facts: ADR-0009, decision 12, says that the hub examines the sessions "after every `LISTEN` reconnect, and every 5 seconds". A lost `NOTIFY session_ended` delays a closure "by at most 5 seconds".
   - Facts: DEC-45.8 (C) says: "Sign-out sends `NOTIFY session_ended`. A 5-second reconciliation and a re-examination after each `LISTEN` reconnect cover a lost notification."
   - Facts: `RECONCILE_SECONDS = 3.0` in `api/src/pm/live/registry.py:41`. Spec 027 (PM-52 A) sets a 3-second cadence, a 1-second query limit and a 1-second close frame, so the bound is 5 seconds.
   - Options: A. a DEC and an ADR amendment state both values together. The reconciliation runs every 3 seconds, and the closure comes within 5 seconds of a lost notification. B. the code uses a 5-second cadence. The bound is then more than 5 seconds.
   - Recommendation: A. The code keeps the 5-second closure bound. An ADR edit alone leaves the DEC-45.8 text unresolved, so the DEC and the ADR change together.
   - Answer (2026-12-20, DEC-50.12): A. DEC-50.12 and an ADR-0009 amendment state both values. The reconciliation runs every 3 seconds, and the closure comes within 5 seconds of a lost notification.
8. **The catalogue still names packet 049 and the live packets as not on main.**
   - Facts: packet 049 merged as `da16cff` before the catalogue merged as `01ae334`, both on 2026-12-14. The catalogue, sections 9.3 and 12 and open items 6 and 15, still lists 049, 029, 030, 032 and 033 as not on main.
   - Facts: the run record cites the real tests, for example `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority` for AT-05.4.
   - Options: A. the catalogue stays the input at `dfc61a1`, and the run record holds the current evidence. Packet 060 changes only the catalogue status line. B. a docs packet updates the catalogue evidence to `9f15750`.
   - Recommendation: A for Increment 2. The run record is the evidence. The Increment 3 catalogue can cite main at its own commit.
   - Answer (2026-12-20, DEC-50.13): A. The catalogue stays the input at `dfc61a1`, and the run record holds the current evidence. The catalogue does not change.
9. **AT-31 screen sizes and the WCAG 2.2 evaluation: now or before the pilot.**
   - Facts: DEC-47.7 (C) says that the supported screen sizes and the WCAG 2.2 A and AA evaluation are final in Increment 7. The Increment 7 row is "Pilot and production readiness".
   - Facts: test plan 013 places the evaluation "before the pilot". Spec 047 recommends the widths 320, 390 and 768 CSS pixels and 200% zoom for the packet 033 sessions. The manual script uses 375 CSS pixels only.
   - Options: A. keep DEC-47.7. Increment 2 has no screen-size or WCAG verdict. B. add the widths of spec 047 to the Increment 2 sessions as early feedback, with no verdict. C. a DEC brings the WCAG 2.2 evaluation into Increment 2.
   - Recommendation: A. DEC-47.7 decides it. B is cheap if David wants early feedback.
   - Answer (2026-12-20, DEC-50.14): A. Keep DEC-47.7. Increment 2 has no screen-size or WCAG verdict.
10. **The demo slice and DEC-37.16.**
    - Facts: DEC-37.16 says that packets 012 and 013 count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass. Section 6 shows 13 of 45 parent tests at Pass for their Increment 2 parts.
    - Options: A. apply DEC-37.16 as written (DEC-47.13). B. a DEC changes the conditions.
    - Recommendation: A. The answer of DEC-47.13 stands.
    - Answer (2026-12-20, DEC-50.15): A. DEC-37.16 applies as written. DEC-47.13 stands.
11. **GitHub run results that this record did not read.**
    - Facts: David reported that `E2E` run 50048800750 passed on `9f15750`. The run environment of packet 060 denies `gh`, so the record cites the report of David.
    - Facts: CI run 50048800568 had no result when packet 060 started. Packet 060 did not read its result.
    - Options: A. David confirms both run results in the DEC-49 packet. B. a later run record reads them.
    - Recommendation: A.
    - Answer (2026-12-20, DEC-50.16): A. David confirms both run results. `E2E` run 50048800750 and `CI` run 50048800568 on `9f15750` both completed with success. David read them from the GitHub API on 2026-12-20.
12. **The outbox lock wait on the central PostgreSQL 17 instance.**
    - Facts: DEC-37.10 (C) says: "New check: before the Increment 2 live-update acceptance, measure the outbox lock wait again on the central PostgreSQL 17 instance at the FIX-02 workload." It also says: "If that p95 is more than 50 ms, per-stream ordering gets a review then."
    - Facts: decision PM-129 A (David Tidey, 2026-12-15) says: "The run on the central instance stays open until the central PostgreSQL 17 instance of the organisation exists (OI-12, OI-13)." It also says: "This open run is not a blocker."
    - Facts: packet 033 measured the lock wait on a throwaway PostgreSQL 17.12 test container. The highest p95 was 7.9 ms (live measurement record, section 4.2). PM-129 A is not a DEC.
    - Options: A. run the measurement on the central instance and record it before Increment 2 acceptance. The record, section 6, gives the command. B. a DEC replaces the condition of DEC-37.10 with the test container run. C. a DEC defers the central instance run with the four DEC-37.2 fields, to the moment the instance exists.
    - Recommendation: C. The instance does not exist yet, and DEC-37.10 is C, so only a DEC can move it. PM-129 A already gives the reason.
    - Answer (2026-12-20, DEC-50.17): C. A DEC defers the central instance run with the four DEC-37.2 fields, to the moment the central PostgreSQL 17 instance exists (OI-12, OI-13).
13. **AT-130.1 failed its threshold in one of two runs on the acceptance commit.**
    - Facts: `make measure-at130` run `f4ee35ef14fa` on `9f15750` gave a p95 of 1,171.8 ms over 200 changes. The threshold is 1,000 ms. The sample was valid, with 0 misses and no problem.
    - Facts: the 10 reconnect changes (5% of the sample) took 1,431.9 to 5,062.4 ms. So the p95 is the largest of the other 190 values, one move of 1,171.8 ms. The p95 of the normal changes was 720.4 ms.
    - Facts: the rerun `34d600c83bdb` passed with a p95 of 862.2 ms. Other jobs ran tests on the host, and the load average was about 5 on 4 CPUs in both runs.
    - Facts: packet 056, round 4, measured a p95 of 811.6 ms at a load average of 1.3 (live measurement record, section 15.7). The record, section 3.2, says: "With more than 5% reconnect changes, the p95 is more than one second."
    - Options: A. repeat the AT-130 run on a quiet host, and record that run as the acceptance evidence. B. a fix packet reduces the slow tail of the normal changes or the reconnect time, as PM-131 B did for the burst. C. accept the result of the rerun.
    - Recommendation: A, then B if a run on a quiet host also fails. The margin of the p95 is small with 5% reconnect changes.
    - Answer (2026-12-20, DEC-50.18): A, then B. Repeat the AT-130 run on a quiet host, and record that run as the acceptance evidence. A fix packet follows only if a quiet-host run also fails.

14. **Condition 2: no browser end-to-end check of the purge invalidation.**
    - Facts: DEC-45, build-plan condition 2, asks for a test of the purge invalidation on a connected client. DEC-47.15 moves that test to packets 028 and 032.
    - Facts: two partial checks exist. The server test `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` uses a live client. The Vitest case "the purge invalidation removes the purged row from the open inbox" uses an injected frame.
    - Facts: spec 032, "Follow-ups", says: "A later test-harness packet adds the browser end-to-end check of the 90-day purge (AT-64.8, AT-64.10, DEC-47.15). PM-126 A accepts this gap for packet 032." PM-126 A covers packet 032 only. It is not a DEC.
    - Facts: AT-64.8 and AT-64.10 are Gap.
    - Options: A. a test-harness packet adds the browser end-to-end case before Increment 2 acceptance. B. a DEC accepts the two partial checks as the condition 2 evidence. C. a DEC defers the browser case with the four DEC-37.2 fields.
    - Recommendation: A. Spec 032 already plans the packet, and condition 2 is C.
    - Answer (2026-12-20, DEC-50.19): A. A test-harness packet adds the browser end-to-end case (AT-64.8, AT-64.10) before Increment 2 acceptance.

15. **The denied writes (403) of the UX-01 checklist are not reachable on the demo stack.**
    - Facts: AT-136 asks for the denied state of each write action. The catalogue cases AT-136.14, AT-136.17, AT-136.22 and AT-136.26 expect 403, and their Vitest cases use a stubbed answer.
    - Facts: on `9f15750`, a move, an edit, a drop or a reorder gets 403 only in two cases. The project is Completed, Cancelled or archived, or the task is archived. The demo data has no task there, and no Increment 2 screen changes that state.
    - Facts: "Create project" gets 403 by the role of the user, not by the state of a project. A Portfolio viewer gets 403 (`api/tests/test_project_create_api.py::test_viewer_cannot_create`). A viewer has no "Create project" control, so the 403 needs a role change while the form is open. `web/src/ProjectForm.test.tsx` "a viewer role change on the server gives 403 in the form" shows the message with a stubbed answer.
    - Facts: the manual script marks these M5 cells "Not reachable on the demo stack".
    - Options for the task writes: A. a later packet adds a test setup that reaches the cells. An example is a demo project in the Completed state with a task. B. a DEC accepts the Vitest cases with a stubbed 403 as the evidence. C. a DEC defers the cells with the four DEC-37.2 fields, to the increment that adds the project lifecycle screens.
    - Options for "Create project": D. a controlled browser check. Browser B, signed in as `contributor`, reads the CSRF token from `GET /api/v1/me` in the browser console. An administrator then sets the role of B to Portfolio viewer. B sends `POST /api/v1/projects` with the body `{"name": "Denied check"}` and the token in `X-PM-CSRF-Token`, from the console of the same page. The expected answer is 403. Limit: D checks the API answer only, not the message of the form. The role change closes the live subscription, and the screen can remount (`web/src/App.tsx:559`) and discard an open form, so the form path depends on timing. E. a DEC accepts the stubbed Vitest case and the API test as the evidence.
    - Recommendation: A for the task writes, because a seed change is small and shows the real 403 message. D for "Create project", because it shows the real 403 of the API on the demo stack. The stubbed Vitest case still covers the message of the form.
    - Answer (2026-12-20, DEC-50.20): A for the task writes: a later packet adds a test setup that reaches the cells. D for "Create project": a controlled browser check shows the real 403 of the API.

## 9. Follow-ups

This record changes no other file except the catalogue status line. A later packet can fix these stale or inconsistent statements:

1. `docs/reviews/gate-i2-evidence.md`, N-017 and section 8, item 10: packets 016, 029 and 034 and DEC-39 deliver the parts that they list as open.
2. `docs/requirements/06-delivery-and-acceptance.md`, the DEC-38 note: "the AT-108 browser cases are open item OI-16". Packet 034 runs them.
3. `docs/specs/025-live-updates-design.md`, "Replacement gates": the R-002 and N-005 rows give "Increment 3" for the whole AT-101. DEC-45, build-plan condition 3, sets a later validation packet.
4. `docs/specs/025-live-updates-design.md`, packet 030: two "Migration:" lines.
5. `CLAUDE.md` lists the operator commands without `notifications-purge` (spec 031, "Follow-ups").
6. `docs/test-plans/018-admin-screens.md`: "The P downgrade after a warning waits for a decision". DEC-41.2 decided the refusal.
7. `docs/requirements/03-access-control.md`, AT-111: the P audit of the downgrade. Catalogue question Q5.
8. `docs/specs/031-notification-inbox.md`, line 136: the timer calls `_run_purge()`, not `run_notification_purge()` (item 6).
9. 06-delivery-and-acceptance: the result notes that specs 043, 044, 045 and 047 propose in their "Follow-ups".
