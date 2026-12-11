# Increment 2 acceptance check and GATE-I2 review record

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-acceptance.md` |
| **Date** | 2026-12-11 |
| **Commit on main** | `6d66c84` (merge of PR #76, packet 027) |
| **Status** | Evidence for the approver. This record decides nothing |
| **Approver** | David Tidey (DEC-37.1) |

## 1. Purpose, scope and status

David Tidey asked for the Increment 2 acceptance check and the GATE-I2 review on 2026-12-11. This record gives the evidence for that review.

- It shows the state of GATE-I2 and GATE-I2.P on main at `6d66c84`.
- It shows the state of each approved deferral that is due at Increment 2 acceptance.
- It shows the state of each Increment 2 deliverable and of each acceptance test with an Increment 2 part.
- It lists the gaps and the packets that close them.
- It lists questions for the approver.

This record decides nothing. It changes no requirement, marker, decision, test result or replacement gate. A later DEC docs packet records the answers of the approver, as DEC-37 did for `docs/reviews/gate-i2-evidence.md`.

A gap in this record is a fact about main. It is not a defect of this record.

### 1.1 Sources

- 06-delivery-and-acceptance: sections 2.1, 2.3 (Increment 2 row) and 2.4, the index in section 5.2 and the test bodies. Section 2.1 holds GATE-I2, GATE-I2.P and the DEC-36 and DEC-37.16 notes.
- 03-access-control: sections 2.5, 2.8 and 2.9 (AC-27, AC-28, AC-29) and the tests in section 5.
- `docs/reviews/gate-i2-evidence.md`: sections 2.2, 3, 3.1, 4, 7 and 8.
- 07-decision-register: DEC-36, DEC-37, DEC-42, DEC-44, DEC-45 (with DEC-45.15 and the build-plan conditions) and DEC-46.
- The build plan of `docs/specs/025-live-updates-design.md`, section "Build plan", with its `Depends on:` lines.
- The specs and test plans of the merged packets, and the tests on main.

### 1.2 Packets merged after GATE-I2.P passed

GATE-I2.P passed with DEC-37 (PR #40, merge `55a7d47`, 2026-12-06). The command `git log --merges 55a7d475..6d66c84` lists these packet merges after it:

| Packet | Subject | PR | Merge commit |
|---|---|---|---|
| 015 | Browser smoke test | #43 | `ed06be1` |
| 016 | Browser smoke test in CI | #45 | `0275e74` |
| 017 | Board order, reorder and Sort by | #51 | `c9bcef4` |
| 018 | Administration screens | #53 | `3855c46` |
| 019 | Task detail, edit, assignees and activity read | #56 | `5eaf76b` |
| 020 | `setup-uv` line | #48 | `448dbed` |
| 021 | CLAUDE.md sync | #50 | `cf47b2a` |
| 022 | e2e image pull | #52 | `8a88a3e` |
| 023 | Retired-team task move | #58 | `b48b8c0` |
| 024 | My tasks and the board filters | #59 | `6620392` |
| 025 | Live updates design (docs) | #60 | `dbe505f` |
| 026 | Outbox and the live hub core | #67 | `03b68ce` |
| 027 | WebSocket endpoint and session rules | #76 | `6d66c84` |
| 031 | Notification inbox, read side | #75 | `ef94123` |
| 034 | AT-108 browser cases | #71 | `013dcae` |
| 035 | Lock-order tests for column and task rows | #72 | `bc9727c` |
| 036 | Team change is an access change | #62 | `7ed2ae1` |
| 037 | Basic search | #66 | `68e1719` |
| 038 | Operator writes increment the disclosure revision | #68 | `5dcd4b0` |
| 039 | Read snapshot and actor | #70 | `03fc40c` |
| 040 | Flaky administration access test | #73 | `62180cc` |
| 041 | Assignee user lock order | #74 | `4841254` |
| 042 | Flaky project create test | #77 | `883a8d6` |

Packets 012 (PR #37, `46bbd1c`) and 013 (PR #39, `9e14239`) merged before DEC-37, on 2026-12-05 and 2026-12-06, under DEC-36. The docs packets for DEC-38 to DEC-46 also merged in this range. Spec 025 build packets 028, 029, 030, 032 and 033 are not on main.

## 2. How to read this record

### 2.1 Status values

Each acceptance test, deferral and condition has exactly one status:

| Status | Meaning in this record |
|---|---|
| Pass | A test on main proves every bullet of the Increment 2 part. The row cites `file::test` |
| Partial | A test on main proves some bullets of the Increment 2 part. The row names the bullets without evidence |
| Not built | The feature is not on main. The row names the build-plan packet that delivers it, or "no packet planned" |
| Not run | The feature is on main, but no test proves it. The row names the missing test |

Each deliverable in section 5 has one of three values: Built, Partly built or Not built.

### 2.2 Rules for the evidence

- "Evidence" means a test on main at `6d66c84` that this record read.
- A pytest reference has the form `file::test`. A Vitest or Playwright reference gives the file and the test title in quotes.
- `make test` runs the pytest and Vitest tests. It does not run the Playwright tests in `e2e/`. The `E2E` workflow and `make e2e-dev` run them (DEC-39).
- A "Result (date)" line in 06 counts only if the test that it cites is still on main. 06 has two such lines, for AT-98 and AT-137. Both cite `api/tests/test_search_api.py` and `api/tests/test_search_terms.py`. Both files are on main. 03 has no "Result (date)" line.
- A deferral does not supply evidence. A deferral is not automatic acceptance (DEC-37.2).
- The Increment 2 part of a test comes from the planned increment column of the 06 index. A team board part, a comment part or a project page part that the index places later is not part of Increment 2.

## 3. GATE-I2 status

### 3.1 GATE-I2.P

GATE-I2.P (06, section 2.1) names three C items that are necessary to pass the gate. The gate record, section 4, evaluates them.

| Item | Result in the gate record | Source |
|---|---|---|
| 1. An approved option for each High finding | Present. 31 findings have an approved option. 12 are settled. 19 have an approved deferral of their evidence | Gate record, section 4, item 1. DEC-37.8–DEC-37.13 |
| 2. An adopted Increment 2 default set | Present. DEC-31.1 adopts DEC-01–DEC-14 | Gate record, section 4, item 2 |
| 3. Recorded foundation evidence (identity, direct-request non-disclosure, clean-checkout sign-in) | Present | Gate record, section 4, item 3. DEC-37.7 |

The record shows that GATE-I2.P passes with 19 approved deferrals (gate record, section 4, "Result (2026-12-06, DEC-37)"). The gate record also says: "The 19 deferrals are not automatic acceptance (DEC-37.2). Their evidence is due at the replacement gates in section 3.1."

### 3.2 GATE-I2

GATE-I2 (C) says: "Settle these High review findings before Increment 2 begins". Each DEC-30.1 finding "closes with its document fix and the matching foundation evidence".

- 12 findings have the status "Settled: decision and evidence present" (gate record, section 3).
- 19 findings have an approved deferral. Their foundation evidence moves to a replacement gate (gate record, section 3.1).
- DEC-42 and DEC-44 state "GATE-I2 passed (DEC-37)" as a fact for packets 019 and 024.
- The gate record does not record that Increment 2 begins (section 4, last sentence).

The documents therefore treat GATE-I2 as passed for the start of Increment 2. The deferred evidence is still open. Section 4 of this record gives its state on main. This record does not say that Increment 2 is accepted.

### 3.3 Feature acceptance rule

06, section 2.1, "Feature acceptance", is C (TEST-01, DEC-14). It says: "An increment is accepted when every atomic child case mapped to it passes." A parent test passes only when all its child cases pass. Section 6 applies this rule to the parent tests. Main has no catalogue of atomic child cases (refer to section 8, item 9).

## 4. Deferrals due at Increment 2 acceptance

### 4.1 Deferrals of the gate record, section 3.1

This table holds the rows of the gate record, section 3.1, that are due at Increment 2. Their replacement gate names "Increment 2 acceptance" or "Increment 2 feature acceptance". DEC-45.15 revises some of these gates.

| Finding | Increment 2 part as written | Evidence on main | Status | Closing packet |
|---|---|---|---|---|
| R-001 (DEC-37.13, DEC-45.15) | "Increment 2 acceptance: the project-board and task-page part of AT-100 (packet 028)". Two runs with a project-board watcher and a task-page watcher. Frames and refetches are equal. No frame carries a sequence, resume token, count, field value or revision | Groundwork only: `api/tests/test_live_hub.py::test_no_pos_leaves_the_hub`, `api/tests/test_outbox_events.py::test_payloads_hold_identifiers_only`. Main has no subscriptions, so no watcher exists | Not built | 028 |
| R-005 (DEC-37.12, DEC-45.15) | "Increment 2 acceptance: the viewer and project-board parts of AT-92 (packet 028)". A Contributor without access cannot subscribe and receives no reorder frame. Reorder frames carry no rank | Viewer direct requests: `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` (Move to top only), `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` (column move). No rank in a response: `api/tests/test_demo_slice.py::test_no_rank_in_any_response`. Missing: the subscription denial and the reorder frame check. Missing: viewer requests for Move to bottom, Move up and Move down. Missing: a test that an ungranted Contributor's reload after the reorder shows no change and no hidden positions or counts | Partial | 028 for every missing part. DEC-45.15 assigns the viewer and project-board parts of AT-92 to packet 028 (`docs/requirements/07-decision-register.md:1356`) |
| R-008 (DEC-37.8) | "Increment 2 feature acceptance. AT-105 must pass" | None. Main has no project-link change. DEC-42.2: "A separate packet builds the project-link change, with AT-17 and AT-18" | Not built | No packet planned |
| R-009 (DEC-37.9) | "Increment 2 feature acceptance. AT-106 must pass" | Groundwork only. No test runs an AT-106 write. Mechanism tests: `api/tests/test_protected_write.py::test_waits_for_access_change`, `api/tests/test_task_team_access.py::test_team_change_waits_for_write`, `api/tests/test_task_team_access.py::test_write_waits_for_team_change`, `api/tests/test_outbox_access.py::test_old_team_write_waits_then_denied`. Helper rule: `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`. Missing: the three AT-106 scenarios (project-link move, bulk team change, owner-only RAG change) | Not built | Project-link move: no packet planned. Bulk team change: Increment 3. RAG change: Increment 4. Refer to section 8, item 2 |
| R-014 (DEC-37.11, DEC-45.15) | "Increment 2 feature acceptance: the Increment 2 part of AT-107 (packet 029)". The purge on `subscription.closed` after a membership removal, the drag cancel and the editor purge. A web test drives `view.refetch` | None. Main has no live client module in `web/src/`. The sign-out purge only: `web/src/api.test.ts` "clearBrowserState empties storage and the history state" | Not built | 029 |
| N-002 (DEC-37.13, DEC-45.15) | "Increment 2 acceptance: the lock-order tests for column and task rows (packet 035)" | `api/tests/test_lock_order_board.py::test_move`, `api/tests/test_lock_order_board.py::test_team_change`, `api/tests/test_lock_order_concurrency.py::test_opposite_moves_across_two_columns`, `api/tests/test_lock_order_concurrency.py::test_adversarial_opposite_column_order_deadlocks` | Pass | 035 (merged, PR #72) |
| N-005 (DEC-37.12, DEC-45.15) | "In Increment 2, AT-65 and AT-90 show no replay after a reconnect (packet 029)" | None. Main has no live client and no subscriptions | Not built | 029 (with 028 for the server part of AT-90) |
| N-017 (DEC-37.13) | "Increment 2 acceptance, AT-108". DEC-45.15 changes nothing for N-017 | Packet 034: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". `e2e/tests/at108-back-forward.spec.ts` "Back and Forward after sign-out, and for the next user, show no data of A (AT-108)". `e2e/tests/at108-restored-tab.spec.ts` "a tab restored from the back-forward cache shows no data of A (AT-108)". `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". `e2e/tests/at108-screen-signed-out.spec.ts` "a screen 401 and the /me 401 purge the same state: ${order.name} (AT-108)" (the screen 401 in both orders). Missing: the live part (the push to the other tabs at sign-out, no queued refetch after the session end). Missing: a sign-in in a new tab does not purge the shared storage of the previous account. David accepted this for now (PM-34 A, 2026-12-09). The first packet that stores data in the browser adds the purge (test plan 034, "Known gaps"). Missing: a failed purge leaves the page on "Loading." (PM-37 A). A web packet handles it. Test plan 034 also names a focus-frame gap until packet 029. The suspended tab has a Vitest simulation only, because headless Chromium cannot suspend a page | Partial | 029. The shared-storage purge: the first packet that stores data in the browser (PM-34 A). The failed purge: a web packet, no number |

Not due at Increment 2 acceptance: R-002. DEC-45.15 gives it "None" for Increment 2. Its gate is a later validation packet that depends on the project-link packet and on the Increment 3 live team board (DEC-45, build-plan condition 3).

Counts for section 4.1, from the rows:

| Status | Count | Findings |
|---|---|---|
| Pass | 1 | N-002 |
| Partial | 2 | R-005, N-017 |
| Not built | 5 | R-001, R-008, R-009, R-014, N-005 |
| Not run | 0 | |
| Total | 8 | |

### 4.2 Other conditions before Increment 2 acceptance

These conditions are not rows of the gate record, section 3.1. A DEC places each of them before Increment 2 acceptance or in a named Increment 2 packet.

| Condition | Source | Evidence on main | Status | Closing packet |
|---|---|---|---|---|
| AT-102 still runs in Increment 2 | DEC-37.14 (R-003, N-001) | Groundwork only (test plan 026): `api/tests/test_outbox_access.py::test_old_team_write_waits_then_denied`. Main has no subscriptions | Not built | 028 |
| Outbox lock wait on the central PostgreSQL 17 instance at the FIX-02 workload, before the Increment 2 live-update acceptance | DEC-37.10 (R-010) | None. Main has no FIX-02 scale profile generator | Not run | 033. The FIX-02 profile: no packet planned (section 8, item 8) |
| Access-change wait at the real workload (R-038), before the Increment 2 live-update acceptance | DEC-37.15 | None | Not run | 033 |
| Every protected write uses the protected-write helper, with an inventory test | DEC-37.9 | `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`, `api/tests/test_write_inventory.py::test_adversarial_write_without_helper_detected` | Pass | 018 (merged) |
| Condition 1, late notifications: a refresh finds newly committed rows independently of `created_at` | DEC-45 build-plan condition 1 | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff`, `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` | Pass | 031 (merged) |
| Condition 2, purge invalidation, with a test on a connected client | DEC-45 build-plan condition 2. It says: "Packet 031 must also test this on a connected client" | Hub side: `api/tests/test_notification_purge.py::test_purge_publishes_one_event_per_recipient`. Missing: the check on a connected client. Packet 031 merged without it. Spec 031, "Follow-ups", moves it to packets 028 and 032 | Partial | DEC-45 names 031. Spec 031 names 028 and 032. No DEC records this move (section 8, item 14) |
| Condition 4, the operational-task part of AT-86 | DEC-45 build-plan condition 4 | None | Not built | 028 |

## 5. Increment 2 deliverables

The deliverables come from the Increment 2 row of 06, section 2.3, and from section 2.4 with its live part.

| Deliverable (06 text) | Status | Packet and PR | Merge commit | Note |
|---|---|---|---|---|
| Project/task creation | Partly built | 012 (#37), 013 (#39) | `46bbd1c`, `9e14239` | Project creation is built. The task create form has no assignees field, and no owner and visibility notes before save (KX-06, `docs/specs/013-demo-web.md:239`). `web/src/TaskForm.tsx` has neither on main. No packet planned |
| Project board | Built | 012 (#37), 013 (#39), 017 (#51) | `46bbd1c`, `9e14239`, `c9bcef4` | |
| Task detail | Partly built | 019 (#56), 024 (#59) | `5eaf76b`, `6620392` | Title, description, responsible team, assignees and activity read (DEC-42.1). Back to board restores the filters and the sort, but not the scroll position or the loaded pages (KX-07 "usable position", `docs/specs/024-my-tasks-filters.md:320`, DEC-44.9). No packet planned |
| Status control and drag | Partly built | 012 (#37), 013 (#39), 017 (#51) | `46bbd1c`, `9e14239`, `c9bcef4` | Move to and drag within a column are built. A drag to another column with a drop position is not built (spec 017, "Follow-ups") |
| Stable ordering | Built | 017 (#51) | `c9bcef4` | |
| Selected board filters | Built | 024 (#59) | `6620392` | DEC-44.1. Team board and custom field filters wait (DEC-44.9) |
| Selected search/My tasks basics | Built | 024 (#59), 037 (#66) | `6620392`, `68e1719` | DEC-44.1, DEC-46 |
| Canonical permission checks | Built | 012, 019, 024, 036, 037, 039 | `46bbd1c`, `5eaf76b`, `6620392`, `7ed2ae1`, `68e1719`, `03fc40c` | The policy layer itself came in packets 008 and 009 |
| Concurrency feedback | Built | 012 (#37), 013 (#39), 019 (#56) | `46bbd1c`, `9e14239`, `5eaf76b` | |
| Assignment notifications | Partly built | 019 (#56) writes the rows. 031 (#75) reads them | `5eaf76b`, `ef94123` | Live delivery and the polling fallback: 032 |
| Activity for the task actions of this increment | Built | 012 (#37), 019 (#56) | `46bbd1c`, `5eaf76b` | |
| Live board (RT-01, RT-02, RT-07) | Partly built | 026 (#67), 027 (#76) | `03b68ce`, `6d66c84` | Outbox, hub and WebSocket endpoint are built. Subscriptions: 028. Web client: 029 |
| Live task detail | Not built | 030 | | The `task:{id}` subscription, the reload on `task.changed` and the refetch of the task page after a reconnect (`docs/specs/025-live-updates-design.md:655`–`:665`). DEC-45.14 and the Increment 2 row put task detail in the live scope (`docs/requirements/07-decision-register.md:1339`, `docs/requirements/06-delivery-and-acceptance.md:142`). Packet 030 depends on 029 |
| Open-editor change notice (RT-03) | Not built | 030 | | |
| Live notifications with the polling fallback (RT-04) | Not built | 032 | | The inbox read side is built (031) |
| Live traffic excluded from the idle clock (RT-05) | Partly built | 027 (#76) | `6d66c84` | Server part built. Client parts: 029, 032 |
| Live-event access checks (AC-27) | Partly built | 026 (#67), 027 (#76) | `03b68ce`, `6d66c84` | Rules 1, 21–23 and the identifier-only payload are built. Rules 2–5, 12, 16–18: 028 |
| Administration screens | Built | 018 (#53) | `3855c46` | |
| Create project and task, move it, reload persistence | Built | 012 (#37), 013 (#39) | `46bbd1c`, `9e14239` | `api/tests/test_demo_slice.py::test_reload_shows_saved_state` |
| Use keyboard/narrow view | Partly built | 013, 017, 024 | `9e14239`, `c9bcef4`, `6620392` | Keyboard controls exist. No test activates them by keyboard alone (section 6.1, AT-31). KX-09 (C) asks for a labelled column selector with counts on phones. Main has none. `web/src/styles.css` stacks the four columns in one column below 60rem. Not built, no packet planned |
| Deny unauthorized direct requests | Built | 012, 017, 019, 024, 031, 037 | `46bbd1c`, `c9bcef4`, `5eaf76b`, `6620392`, `ef94123`, `68e1719` | |
| A second user sees the move within about 1 second without refresh | Not built | 028, 029, measured in 033 | | |
| Run the atomic I2 catalogue | Not built | No packet planned | | Main has no catalogue of atomic child cases (TEST-01) |
| Manual card order with drag and non-drag reorder (KX-04, KX-10) | Partly built | 017 (#51) | `c9bcef4` | Drag between columns with a drop position is not built |
| Board Sort by on standard fields (KX-11) | Built | 017 (#51) | `c9bcef4` | |
| Display IDs on cards and in search (KX-02, FND-01) | Built | 012 (#37), 013 (#39), 037 (#66) | `46bbd1c`, `9e14239`, `68e1719` | |
| Start-up catch-up: export file expiry (C, JOB-03) | Not built | No packet planned | | Main has no export code. Exports come in Increment 6 |
| Start-up catch-up: outbox and session purge (P, OPS-01 note) | Built | 026 (#67), 027 (#76) | `03b68ce`, `6d66c84` | DEC-45.10, DEC-45.17 |
| Section 2.4 slice without its live part (the demo slice) | Built | 012 (#37), 013 (#39) | `46bbd1c`, `9e14239` | DEC-36 |
| Section 2.4 live part: a second contributor sees the status change within about 1 second | Not built | 028, 029, measured in 033 | | Section 2.4 is complete only after this part and the reload check pass |

## 6. Acceptance tests with an Increment 2 part

### 6.1 Tests whose index entry names Increment 2

These rows come from the index of 06, section 5.2. The 03 rows of that index show "—", and 03 has no increment column.

| AT | Increment 2 part (index) | Status | Evidence | Missing bullets and closing packet |
|---|---|---|---|---|
| AT-01 | 2 | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects`, `api/tests/test_project_create_api.py::test_created_project_in_every_list`, `api/tests/test_project_create_api.py::test_viewer_cannot_create`, `api/tests/test_demo_slice.py::test_reload_shows_saved_state` | |
| AT-05 | 2 | Partial | `api/tests/test_task_assignees_api.py::test_cards_show_assignees` (one responsible team, three assignees on one card), `api/tests/test_task_assignees_api.py::test_add_assignee` | "No special lead-assignee privilege": not run. No test gives each of several assignees the same write and checks the result. `api/tests/test_task_edit_denials.py::test_who_can_write` uses a task with no assignee. No packet planned |
| AT-06 | 2 | Partial | `api/tests/test_board_api.py::test_empty_board_shape`, `api/tests/test_task_move_api.py::test_any_state_to_any_other`, `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" | "any project or team board": main has no team board read route and no team board screen. The index gives no later increment for this part. No packet planned (section 8, item 4) |
| AT-07 | 2 | Partial | `api/tests/test_task_move_api.py::test_who_moves` (a Platform member moves a task of team Data), `api/tests/test_task_edit_denials.py::test_who_can_write` (a Contributor of no team edits a Platform task), `api/tests/test_task_edit_denials.py::test_not_readable`, `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | The edit part "from another team": not run. No test has a member of another team edit the task. The editors in `test_who_can_write` are Platform members or a Contributor of no team. No packet planned |
| AT-13 | 2 | Pass | `api/tests/test_task_create_api.py::test_create_project_task`, `api/tests/test_task_assignees_api.py::test_cards_show_assignees` (a card with no assignee), `api/tests/test_task_move_api.py::test_any_state_to_any_other` | DEC-43 refuses a move out of Done for a task of a retired team. The test uses active teams |
| AT-28 | 2 | Pass | `api/tests/test_task_edit_api.py::test_stale_revision`, `api/tests/test_task_edit_concurrency.py::test_concurrent_edits`, `api/tests/test_task_move_api.py::test_stale_workflow_revision`, `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state". `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" | |
| AT-31 | 2 (final in 7) | Partial | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" proves that the reorder buttons take focus and send the right request. The test sends a click after the Enter key, so it does not prove keyboard activation. Test plan 013 records the project, task and status journey by keyboard and by click | Keyboard activation alone: not run, no test. The KX-09 column selector for phones: not built, no packet planned. C: the live announcements do not move focus (029, 030). P: the manual sessions with live updates (033). The supported screen sizes and the WCAG 2.2 evaluation: test plan 013 places them before the pilot. The comment journey: Increment 3 |
| AT-37 | 2 | Pass | `api/tests/test_task_create_api.py::test_longest_title`, `api/tests/test_task_edit_api.py::test_invalid_body`, `api/tests/test_storable_text.py::test_every_client_string_refuses_nul`, `api/tests/test_project_create_api.py::test_validation`, `api/tests/test_board_paging_api.py::test_each_card_once`, `api/tests/test_projects_api.py::test_adversarial_total_before_pagination` | |
| AT-62 | 2 (team board in 3, project page and archive in 4) | Not built | None | Project board parts: 029. Task detail part: 030. Time measure: 033 |
| AT-63 | 2 | Not built | None | 030 |
| AT-64 | 2 (comment notifications in 3) | Not built | The inbox read side only: `api/tests/test_inbox_api.py::test_unread_count`, `web/src/Inbox.test.tsx` "lists the notifications with a direct task link" | Live update without refresh, the 60-second polling fallback and the refetch when the connection returns: 032 |
| AT-65 | 2 | Not built | None | Board part: 029. Task detail part: 030 |
| AT-66 | 2 (dashboards in 5) | Partial | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity`, `api/tests/test_live_deadlines.py::test_idle_deadline`, `api/tests/test_sessions.py::test_idle_deadline_with_tolerance` | Received events (no event frames before 028). Refetches after a live event or a reconnect are background requests: 029. Notification polling sends no marker: 032 |
| AT-95 | 2 (team board in 3) | Partial | `api/tests/test_task_reorder_api.py::test_other_board_keeps_order`, `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom`, `api/tests/test_task_reorder_api.py::test_order_survives_reload`, `api/tests/test_task_edit_api.py::test_edit_title_and_description` (both ranks stay). `api/tests/test_task_assignees_api.py::test_cards_show_assignees` (the card with three new assignees stays first), `api/tests/test_task_edit_api.py::test_team_change` (bottom of its current column on the new team board) | Bullet 3, a drag to another column with a drop position: not built, no packet planned. Bullet 5, an assignee removal keeps the position: not run, no test. Bullet 5, comments: Increment 3. Bullet 6, return after a project-link change: not built, no packet planned. Return after a restore: Increment 4 |
| AT-96 | 2 | Partial | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" (focus and the request, with a click after the Enter key). `api/tests/test_task_reorder_api.py::test_top_and_bottom_whole_column`, `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed`, `api/tests/test_task_reorder_api.py::test_narrow_operation`, `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` | Live bullet (new order within about 1 second): 029, measured in 033. Filter bullet (place relative to visible neighbours): not run. No test, no packet planned. Keyboard activation alone: not run, no test |
| AT-97 | 2 (custom fields in 3) | Pass | `api/tests/test_board_sort_api.py::test_sort_options`, `api/tests/test_board_sort_api.py::test_default_and_cleared_sort`, `api/tests/test_board_paging_api.py::test_each_card_once`, `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off", `web/src/BoardOrder.test.tsx` "a board address with a sort loads the sorted board". `web/src/TaskDetail.test.tsx` "Back to board with state %j" (the return keeps `sort=title&dir=desc`) | The standard options cannot be empty, so the empty-values bullet has no Increment 2 case. Test plan 017 records the `NULLS LAST` order. Team board bullets: Increment 3 |
| AT-98 | 2 (risks/issues in 4) | Partial | `api/tests/test_task_create_api.py::test_create_project_task`, `api/tests/test_task_create_api.py::test_display_numbers_increase`, `api/tests/test_task_detail_api.py::test_detail`, `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team", `api/tests/test_search_api.py::test_exact_display_id_of_new_task`, `api/tests/test_search_api.py::test_task_id_prefix`, `api/tests/test_search_api.py::test_missing_and_hidden_same_body`. The 06 "Result (2026-12-09)" line holds | The ID does not change after a team change: not run, no test. After a project-link move: not built, no packet planned |
| AT-130 | 2 (final in 7) | Not built | None | 033, after 029, 030 and 032. The bullet "with an export running" cannot run before Increment 6 (section 8, item 5) |
| AT-133 | 2 | Partial | `api/tests/test_outbox_purge.py::test_purge_boundary`, `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats`, `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks`, `api/tests/test_session_purge.py::test_timer_runs_session_purge`, `api/tests/test_session_purge.py::test_purge_ended_sessions` | C part, the overdue export file expiry at start-up: not built, no packet planned. Main has no export code (section 8, item 5) |
| AT-136 | 2 (final in 7) | Partial | `web/src/Search.test.tsx` "without a term, shows the prompt and sends no request". `web/src/Search.test.tsx` "a failure offers Try again". `web/src/Search.test.tsx` "an invalid term shows its own message". `web/src/TaskDetail.test.tsx` "pending save". `web/src/Board.test.tsx` "nothing moves on screen before the server answers, and the buttons wait" | The UX-01 checklist record with each item passed or failed: no packet planned. P: the moderated core journeys, the optimistic feedback measurement and the design-system item: no packet planned. P: the accessibility sessions with live updates: 033 |
| AT-137 | 2 (CSV in 6) | Partial | `api/tests/test_search_api.py::test_task_prefix_scope`, `api/tests/test_search_api.py::test_task_id_prefix`, `api/tests/test_search_api.py::test_project_prefix_scope`, `api/tests/test_search_api.py::test_number_alone_order`, `api/tests/test_search_api.py::test_text_and_ri_terms`, `api/tests/test_search_api.py::test_canonical_id_not_a_term`, `api/tests/test_search_api.py::test_missing_and_hidden_same_body`, `api/tests/test_search_api.py::test_no_sequence_disclosure`, `api/tests/test_search_terms.py::test_uuid_term_matches_nothing`. The 06 "Result (2026-12-09)" line is the source result | "A response must not show sequence positions or how many numbers were issued": `test_no_sequence_disclosure` checks one response with no next-page cursor. No test inspects the content of a cursor. No packet planned |
| AT-139 | 2 (team board in 3) | Partial | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" (the reorder actions are off and Move to stays while sorted). `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` (Move to goes to the bottom on both boards, with no sort) | Bullet 2, drag part (a drag to another column while sorted): not built, no packet planned. Bullet 2, Move to while sorted: not run. The two tests show the control and the placement separately. Bullet 4, a sorted move, then clear the sort: not run, no test. Team board repeat: Increment 3 |

### 6.2 Access tests in 03 that another document ties to Increment 2

03 has no planned increment column. A 03 test appears here when another document ties a part of it to Increment 2:

- a replacement gate, DEC-45 or the spec 025 acceptance mapping
- the acceptance mapping of the spec or test plan of a merged packet (AT-15, AT-16, AT-24, AT-38, AT-39, AT-41, AT-110, AT-111)
- DEC-42.2, which ties AT-17 and AT-18 to the project-link packet. The R-008 gate needs that packet.

For a test that a merged spec maps, the Increment 2 part is the part that the spec maps.

| AT | Increment 2 part (source) | Status | Evidence | Missing bullets and closing packet |
|---|---|---|---|---|
| AT-15 | P. The task case that test plan 008 places in Increment 2: removing one route keeps access, removing the last route denies the next task request | Partial | `api/tests/test_access_changes.py::test_removing_routes` (two routes to a project, one removed, then the last). `api/tests/test_task_move_api.py::test_access_loss_applies_next_request` (the last route removed, the task move gives 404) | Two routes to a task, one removed, the task stays readable and writable: not run. A task read after the last route goes: not run. Comments: Increment 3 |
| AT-16 | C part: an assigned task of a restricted project is absent for an ungranted user. This covers My tasks, its options and its counts (spec 024) | Pass | `api/tests/test_my_tasks_api.py::test_scope` (an assigned task of a restricted project, with the responsible team of the reader), `api/tests/test_my_tasks_api.py::test_lost_access` | Team board: Increment 3 |
| AT-17 | The project-link change (DEC-42.2) | Not built | None | No packet planned |
| AT-18 | The project-link change (DEC-42.2) | Not built | None | No packet planned |
| AT-24 | C part: a membership or role change applies at the next check. A suspended user cannot use an existing session (spec 018). P part: a suspended user cannot establish a session | Pass | `api/tests/test_memberships_api.py::test_add_member`, `api/tests/test_memberships_api.py::test_remove_member`, `api/tests/test_users_api.py::test_role_change`, `api/tests/test_users_api.py::test_suspend`, `api/tests/test_my_tasks_api.py::test_scope` (an assignment does not restore access), `api/tests/test_sign_in.py::test_suspended_user_refused_without_session` (P part) | A grant change: main has no grant write route. Grant management comes in Increment 4 |
| AT-38 | Viewer create, move, edit, assignment and task read attempts are denied, also as direct requests (specs 012 and 019) | Partial | `api/tests/test_project_create_api.py::test_viewer_cannot_create`, `api/tests/test_task_create_api.py::test_viewer_cannot_create`, `api/tests/test_task_move_api.py::test_viewer_move_is_not_found`, `api/tests/test_task_edit_denials.py::test_not_readable` (patch, assign, unassign and candidates). `api/tests/test_task_detail_api.py::test_same_404` (a viewer read of a restricted-project task). `api/tests/test_admin_denials.py::test_non_administrators_denied`, `api/tests/test_task_counts.py::test_viewer_reads_counts` (the viewer reads project details) | A viewer read of a task of a project that the viewer can read: not run. No test sends that `GET /api/v1/tasks/{id}`. No packet planned. Comments: Increment 3. Archive, progress updates and risks/issues: Increment 4 |
| AT-39 | C part: membership does not confer Contributor rights. P part: a downgrade removes write access at the next request (spec 018) | Pass | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` (a team grant), `api/tests/test_board_api.py::test_viewer_board_denied` (a person grant and a team grant give no board), `api/tests/test_users_api.py::test_role_change` (P part) | The P sentence on ownership transfer: owner management comes in Increment 4 |
| AT-41 | A viewer sees the project task counts without task IDs. The project board and task requests are denied. A restricted project without a grant is absent from counts (specs 012 and 019) | Partial | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks`, `api/tests/test_board_api.py::test_viewer_board_denied`, `api/tests/test_task_edit_denials.py::test_not_readable` (task writes). `api/tests/test_task_detail_api.py::test_same_404` (a viewer read of a restricted-project task). `api/tests/test_task_selectors.py::test_visible_tasks` (the policy gives a viewer no task record) | A viewer read of a task of a readable project through the task route: not run. `api/tests/test_task_activity_api.py::test_activity_not_readable` covers the activity route of such a task only. No packet planned. Team board: Increment 3. Discussion: Increment 3 |
| AT-83 | Board and task parts (spec 025, packet 028) | Not built | None | 028. Team board: Increment 3. Project page: Increment 4 |
| AT-86 | The operational-task part (DEC-45, condition 4) | Not built | None | 028. Team board departure: Increment 3 |
| AT-88 | Membership removal, downgrade and suspension cases, and a team-change case (spec 025, packet 028) | Not built | None | 028. Grant removal case: Increment 4 |
| AT-89 | Spec 025, packet 027 | Partial | `api/tests/test_live_deadlines.py::test_idle_deadline`, `api/tests/test_live_deadlines.py::test_absolute_deadline`, `api/tests/test_live_session_end.py::test_sign_out_closes`, `api/tests/test_live_session_end.py::test_suspension_closes`, `api/tests/test_live_handoff.py::test_sign_out_commits_first` | "while events and heartbeats continue": the tests send heartbeats only. Event frames: 028 |
| AT-90 | Server part (028), client part (029) | Not built | None | 028, 029 |
| AT-92 | Viewer and project-board parts (R-005, DEC-45.15) | Partial | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` (Move to top only), `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` (column move), `api/tests/test_task_reorder_api.py::test_who_reorders` (granted reorders on a restricted project board). `api/tests/test_task_reorder_api.py::test_unreadable_neighbour_counts_as_left` gives the P part on a team board only | Viewer requests for Move to bottom, Move up and Move down: not run. An ungranted Contributor's reload shows no change and no hidden positions or counts: not run. No live event for a Contributor without access: 028. The P part on a project board. Team board part: Increment 3 |
| AT-100 | Project-board and task-page runs (R-001, DEC-45.15) | Not built | Groundwork only (section 4.1) | 028. Team board run: Increment 3 |
| AT-102 | Spec 025, packet 028. DEC-37.14 | Not built | None | 028 |
| AT-105 | R-008 gate (DEC-37.8) | Not built | None | No packet planned |
| AT-106 | R-009 gate (DEC-37.9). N-002 row of DEC-45.15 | Not built | Groundwork only. No test runs an AT-106 write: `api/tests/test_protected_write.py::test_waits_for_access_change`, `api/tests/test_task_team_access.py::test_team_change_waits_for_write`, `api/tests/test_task_team_access.py::test_write_waits_for_team_change`, `api/tests/test_outbox_access.py::test_old_team_write_waits_then_denied`, `api/tests/test_lock_order_concurrency.py::test_opposite_moves_across_two_columns` | The three scenarios of the test. Project-link move: no packet planned. Bulk team change: Increment 3. Owner-only RAG change: Increment 4 (section 8, item 2) |
| AT-107 | Increment 2 part (R-014, DEC-45.15) | Not built | None | 029. Team board part: Increment 3. Grant removal and viewer project page parts: Increment 4 |
| AT-108 | All browser cases (N-017, DEC-37.13) | Partial | The six Playwright tests of section 4.1, N-017 row. `web/src/App.test.tsx` "a resumed tab that finds another user shows only the fresh screen of that user" (a Vitest simulation of the suspended tab) | The live parts: 029. The shared-storage purge after a sign-in in a new tab: not built, accepted for now (PM-34 A). The failed purge (PM-37 A): a web packet, no number. Test plan 034 records a focus-frame gap until 029 |
| AT-110 | The bootstrap command, mapped by spec 038 | Partial | `api/tests/test_operator.py::test_first_sign_in_without_admin_is_viewer`, `api/tests/test_operator.py::test_bootstrap_creates_administrator`, `api/tests/test_operator.py::test_bootstrap_rerun_changes_nothing`, `api/tests/test_operator.py::test_bootstrap_promotes_existing_profile`, `api/tests/test_operator.py::test_bootstrap_refuses_other_issuer` (P part) | "A rerun creates no second profile and changes no other user": the second half is not run. `test_bootstrap_rerun_changes_nothing` has one profile only. `test_bootstrap_promotes_existing_profile` checks another profile on the first run, not on a rerun. No packet planned |
| AT-111 | C part: administrator A suspends administrator B at once. P part: the audit records the suspension (spec 018) | Partial | `api/tests/test_users_api.py::test_suspend_administrators`, `api/tests/test_users_api.py::test_suspended_administrator_does_not_count` (A cannot downgrade their own role when B is suspended, `409 last_administrator`). `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` (the viewer sign-in, the refusal and the restore), `api/tests/test_operator.py::test_bootstrap_refuses_suspended_profile`, `api/tests/test_operator.py::test_bootstrap_creates_administrator` (audit of the run) | P: "The administrator audit also records the suspension and the downgrade". The audit of an administrator suspension: not run. `test_suspend` checks the audit of a Contributor suspension. `test_suspend_administrators` makes no audit assertion. The refused downgrade writes no audit row (`api/tests/test_users_api.py::test_last_administrator`). Test plan 018 says that the P downgrade "waits for a decision". DEC-41.2 later decided the refusal (section 9) |

### 6.3 Counts

Counts per status, from the rows of sections 6.1 and 6.2:

| Status | Section 6.1 | Section 6.2 | Total | Tests |
|---|---|---|---|---|
| Pass | 5 | 3 | 8 | AT-01, AT-13, AT-28, AT-37, AT-97, AT-16, AT-24, AT-39 |
| Partial | 12 | 8 | 20 | AT-05, AT-06, AT-07, AT-31, AT-66, AT-95, AT-96, AT-98, AT-133, AT-136, AT-137, AT-139, AT-15, AT-38, AT-41, AT-89, AT-92, AT-108, AT-110, AT-111 |
| Not built | 5 | 11 | 16 | AT-62, AT-63, AT-64, AT-65, AT-130, AT-17, AT-18, AT-83, AT-86, AT-88, AT-90, AT-100, AT-102, AT-105, AT-106, AT-107 |
| Not run | 0 | 0 | 0 | |
| Total | 22 | 22 | 44 | |

A row is Partial when at least one bullet has evidence. Some Partial rows also hold bullets that are "not run". Section 7.2 lists them.

The feature acceptance rule (section 3.3) counts a parent test as passed only when all its child cases pass.

### 6.4 Tests that merged specs map, with no Increment 2 part

The specs of merged Increment 2 packets also map these tests. They have no Increment 2 part, so they have no row in sections 6.1 and 6.2.

The 06 index places these 06 tests in another increment:

- Increment 1, or 1 with the final part in 7: AT-35, AT-40, AT-134.
- Increment 3: AT-08, AT-10, AT-11, AT-29, AT-61.
- Increment 4: AT-03, AT-25, AT-27, AT-120.
- Increment 7: AT-129.

AT-78 and AT-80 are 03 tests. The 06 index gives them no increment (row "AT-70–AT-90", `docs/requirements/06-delivery-and-acceptance.md:345`). Their scope comes from their source:

- AT-78 tests export downloads (`docs/requirements/03-access-control.md:439`). Its replacement gate is "Increment 6 acceptance" (R-006, `docs/reviews/gate-i2-evidence.md:127`).
- AT-80 tests a person custom field (AC-26, `docs/requirements/03-access-control.md:441`). Person fields come in Increment 3 (`docs/requirements/06-delivery-and-acceptance.md:143`).

AT-15 has a row in section 6.2, because test plan 008 says "Tasks and comments wait for Increment 2" (`docs/test-plans/008-access-model.md:24`).

## 7. Gaps and the remaining build plan

### 7.1 Build-plan order

The `Depends on:` lines of spec 025, "Build plan", give this order for the packets that are not on main:

| Packet | Depends on | State of the dependencies on main |
|---|---|---|
| 028 Subscriptions and the per-recipient check | 027 | 027 merged (PR #76). 028 can start |
| 029 Live project board (web) | 028. Packet 024 | 024 merged. 028 not built |
| 030 Live task page and the open-editor notice | 029 | Not built |
| 032 Live notifications and the polling fallback | 029 and 031 | 031 merged. 029 not built |
| 033 Live acceptance measurement | 029, 030 and 032 | Not built |

### 7.2 Gaps per closing packet

| Closing packet | Gap | Needed for Increment 2 acceptance |
|---|---|---|
| 028 | AT-83 (board and task parts), AT-86 (operational-task part), AT-88 (Increment 2 cases) and AT-90 (server part). AT-100 (R-001 part), AT-92 (viewer and project-board parts, with the other viewer reorder actions and the ungranted reload, R-005), AT-102 (DEC-37.14) and AT-89 (event frames). DEC-45 condition 2 (with 032) | Yes |
| 028 | PR #76 follow-up (spec 027, "Follow-ups"). After a `LISTEN` reconnect, the hub waits for the session query and the close requests. Only then does it read a backlog | Yes. Spec 027 names it for packet 028 |
| 029 | AT-62 (project board parts), AT-65 (board part), AT-66 (client part), AT-90 (client part) and AT-96 (live bullet). AT-107 (R-014 part), AT-108 (live parts and the focus frame, N-017) and N-005 (no replay). AT-31 (live announcements, with 030). The section 2.4 live part (with 033) | Yes |
| 029 | AT-132 (RT-07 part) | No. The index places AT-132 in Increment 7 |
| 030 | The live task detail deliverable: AT-63, AT-62 (task detail part), AT-65 (task detail part) | Yes |
| 032 | AT-64 (assignment part), AT-66 (polling part), DEC-45 condition 2 (with 028) | Yes |
| 033 | AT-130 (Increment 2 part), AT-31 (P manual sessions) and AT-136 (P accessibility sessions with live updates). The outbox lock wait (DEC-37.10), the access-change wait (DEC-37.15) and the hand-off bounds (DEC-45.12) | Yes |
| No packet planned | The project-link change (AC-15): AT-17, AT-18, AT-105 (R-008), the AT-106 project-link scenario, AT-95 bullet 6 and AT-98 (project-link move) | Yes. The R-008 gate is "Increment 2 feature acceptance" (DEC-37.8). DEC-45 keeps it |
| No packet planned | The AT-106 bulk team change and owner-only RAG scenarios | Contradictory. The R-009 gate keeps "AT-106 must pass" at Increment 2 feature acceptance (DEC-37.9). DEC-45.15 moves the scenarios to Increments 3 and 4 (section 8, item 2) |
| No packet planned | A drag to another column with a drop position (KX-04, DEC-27): AT-95 bullet 3, AT-139 bullet 2, the "drag" of the Increment 2 row | Yes. No DEC moves it |
| No packet planned | Tests for built behaviour ("not run" bullets): AT-05 (no lead-assignee privilege), AT-07 (an edit by a member of another team). AT-95 bullet 5 (an assignee removal) and the AT-96 filter bullet. AT-98 (ID after a team change), AT-139 (Move to while sorted, then clear the sort). AT-31 and AT-96 (keyboard activation alone), AT-137 (cursor content), AT-110 (a rerun with a second profile), AT-111 (an administrator suspension audit). AT-38 and AT-41 (a viewer task read on a readable project), AT-15 (two routes to a task) | Yes |
| No packet planned | AT-06 on a team board | The index says 2 with no later part. Team boards come in Increment 3 (section 8, item 4) |
| No packet planned | AT-133 export file expiry and the AT-130 bullet "with an export running" | The Increment 2 row and the AT-130 text say yes. Exports come in Increment 6 (section 8, item 5) |
| No packet planned | AT-136 UX-01 checklist record, and the AT-136 P parts outside packet 033 | Yes for the C items |
| No packet planned | The KX-09 column selector with counts for phones (AT-31, the "narrow view" of the Increment 2 row) | Yes. KX-09 is C, and no DEC moves it (section 8, item 7) |
| No packet planned | AT-31 supported screen sizes and WCAG 2.2 evaluation | Unclear. Test plan 013 places them before the pilot. The index says "2 (final in 7)" |
| No packet planned | KX-06 in the task create form (assignees, the owner and visibility notes before save). KX-07 "usable position" (the scroll position and the loaded pages on return) | Yes for KX-06. DEC-44.9 says that the KX-07 part waits, with no increment named |
| Packet not numbered | AT-108: the shared-storage purge after a sign-in in a new tab (the first packet that stores data in the browser, PM-34 A). The failed purge (a web packet, PM-37 A) | Accepted for now by PM-34 A. PM-37 A names a web packet |
| No packet planned | The FIX-02 scale profile that packet 033 needs (DEC-37.10, AT-130 at the AT-32 workload) | Yes, for packet 033 (section 8, item 8) |
| No packet planned | The atomic I2 catalogue (TEST-01) | Yes. The Increment 2 row says "Run the atomic I2 catalogue" |

### 7.3 Parts that an existing decision moves to a later increment

| Part | Later increment | Source |
|---|---|---|
| Team board parts of AT-62, AT-95, AT-97, AT-139 | 3 | 06 index (C, DEC-14, TEST-01). Increment 3 row |
| Team board run of AT-100, team board part of AT-92, the whole of AT-104 | 3 | DEC-45.15 |
| AT-107 team board part | 3 | DEC-45.15 |
| AT-107 grant removal and viewer project page parts | 4 | DEC-45.15 |
| AT-101, with its project-link case, and the N-005 reconnect case | A later validation packet after the project-link packet and the Increment 3 live team board | DEC-45.15, build-plan condition 3 |
| AT-106 scenarios | Project-link move when its packet lands, bulk team change in 3, RAG change in 4 | DEC-45.15 (N-002 row) |
| Status-change and comment notifications (AT-64 comment part) | 3 | DEC-42.3. 06 index |
| Team board filters and custom field filters | 3 | DEC-44.9 |
| Archive switch for My tasks and for search | 4 | DEC-44.9, DEC-46.4 |
| Indexed text matching for search | After the OI-12 answer | DEC-46.1 |
| AT-66 dashboard part, AT-62 project page and archive parts | 5 and 4 | 06 index |

## 8. Items for the approver

Each item gives the facts, the options that the documents contain and a recommendation. This record does not answer the items. A deferral needs an owner, reason, impact and replacement gate (DEC-37.2).

1. **The project-link change has no packet.**
   - Facts: the R-008 gate is "Increment 2 feature acceptance. AT-105 must pass" (DEC-37.8). DEC-45 keeps this gate. DEC-42.2 says that a separate packet builds the project-link change, with AT-17 and AT-18. Spec 025 says "The project-link change (DEC-42.2) has no increment yet". The build plan has no packet for it. AT-95 bullet 6, AT-98 and one AT-106 scenario also need it.
   - Options: A. plan a project-link packet before Increment 2 acceptance. B. defer AT-105 with an owner, reason, impact and replacement gate under DEC-37.2, through a DEC.
   - Recommendation: A. DEC-42.2 already decides that a packet builds it, and the R-008 gate is C.
   - Answer (2026-12-11, DEC-47.1): A. Plan a project-link packet (DEC-42.2, AT-17, AT-18) before Increment 2 acceptance. The R-008 gate (AT-105 must pass) stays.
2. **The R-009 gate and DEC-45.15 disagree on AT-106.**
   - Facts: the R-009 gate says "Increment 2 feature acceptance. AT-106 must pass" (DEC-37.9). DEC-45 lists this gate as not changed. DEC-45.15 moves "the AT-106 scenarios to the increments of their features". The project-link move comes when its packet lands. The bulk team change comes in Increment 3, and the RAG change in Increment 4. Main has the AC-28 mechanism tests as groundwork. No test runs an AT-106 write (section 4.1, R-009 row).
   - Options: A. revise the R-009 gate through a DEC, to match DEC-45.15. B. keep the gate. Increment 2 acceptance then waits for the Increment 3 and 4 features. This is option C of spec 025, Decision 15, for the other gates.
   - Recommendation: A, with the same split as the N-002 row of DEC-45.15.
   - Answer (2026-12-11, DEC-47.2): A. A DEC revises the R-009 gate to match DEC-45.15, with the same split as the N-002 row. Each AT-106 scenario is due in the increment of its feature.
3. **A drag to another column with a drop position has no packet.**
   - Facts: the Increment 2 row names "status control and drag". AT-95 bullet 3 and AT-139 bullet 2 need it. Spec 017, "Follow-ups", says that the move route needs a position. No DEC moves it to a later increment.
   - Options: A. plan a small packet before Increment 2 acceptance. B. defer it with the four DEC-37.2 fields, through a DEC.
   - Recommendation: A. The rule is C (KX-04, DEC-27) and the board already has drag within a column.
   - Answer (2026-12-11, DEC-47.3): A. Plan a small packet before Increment 2 acceptance.
4. **AT-06 names team boards, but its index entry has no later part.**
   - Facts: AT-06 says "Given any project or team board". The index says "2". Team boards come in Increment 3 ("Mixed team boards"). For AT-62, AT-95 and AT-139 the index already shows "team board in 3".
   - Options: A. a DEC revises the AT-06 index entry to "2 (team board in 3)". B. keep the entry. Increment 2 acceptance then waits for the team board.
   - Recommendation: A, by the same reason as DEC-45.15.
   - Answer (2026-12-11, DEC-47.4): A. The AT-06 index entry is "2 (team board in 3)".
5. **Two Increment 2 parts need exports, which come in Increment 6.**
   - Facts: the Increment 2 row says "C (JOB-03, DEC-08, DEC-29.2): the export file expiry" in the start-up catch-up. AT-133 has the same C part. AT-130 says "Run the measurement at the AT-32 workload, with an export running". Spec 025 packet 033 says "with an export running when exports exist". Main has no export code.
   - Options: A. a DEC moves the export parts of AT-133 and AT-130 to Increment 6. B. keep them. Increment 2 acceptance then waits for exports.
   - Recommendation: A. The parts cannot run before the feature exists.
   - Answer (2026-12-11, DEC-47.5): A. The export parts of AT-133 and AT-130 move to Increment 6.
6. **Built behaviour that has no test.**
   - Facts: these bullets describe behaviour on main, but no test proves them (section 6):
     - AT-05: each of several assignees has the same write authority, with no lead privilege.
     - AT-07: a Contributor who is a member of another team edits the task.
     - AT-95 bullet 5: an assignee removal keeps the card position. `test_cards_show_assignees` covers the addition.
     - AT-96: a reorder while a filter is active places the card relative to its visible neighbours (DEC-44.5).
     - AT-98: a display ID stays after a team change.
     - AT-139: Move to while a sort is active, then a cleared sort shows the moved card at the bottom.
   - Options: A. add the tests in a small test packet. B. add them to packet 029, which works on the board and its filters.
   - Recommendation: A. The tests do not depend on live updates.
   - Answer (2026-12-11, DEC-47.6): A. A small test-only packet adds the tests.
7. **AT-136 and AT-31 parts without a packet.**
   - Facts: AT-136 (C items) asks for the UX-01 checklist "Record each item as passed or failed, with evidence". Web tests show the distinct states, but no record exists. AT-31 asks for the supported screen sizes and a WCAG 2.2 evaluation. Test plan 013 places that evaluation before the pilot. The index says "2 (final in 7)" for both.
   - Facts: KX-09 (C, `docs/requirements/01-work-management.md:673`) says "On phones, use a labelled column selector with counts" and "Do not squeeze four columns into the viewport". Main has no column selector. Below 60rem, `web/src/styles.css` stacks the four columns in one column. Test plan 019 lists "Narrow screens (KX-09)" under "Not covered by automated tests".
   - Facts: the keyboard tests send a click after the Enter key. No test activates a control by keyboard alone.
   - Options: A. extend the packet 033 record with the UX-01 checklist and the AT-31 Increment 2 part. B. a separate review packet. C. a DEC that states which parts are final in Increment 7.
   - Options for the column selector: D. plan a packet before Increment 2 acceptance. E. defer it with the four DEC-37.2 fields, through a DEC.
   - Recommendation: A for the checklist. C for the screen sizes and the WCAG evaluation, so that the Increment 2 part is clear. D for the column selector.
   - Answer (2026-12-11, DEC-47.7 and DEC-47.8): A for the checklist, and the packet 033 record includes the Increment 2 part of the UX-01 checklist. DEC-47.7 states that the AT-31 screen sizes and WCAG 2.2 evaluation are final in Increment 7. D for the column selector.
8. **The FIX-02 scale profile has no packet.**
   - Facts: DEC-37.10 requires the outbox lock wait at the FIX-02 workload before the Increment 2 live-update acceptance. AT-130 runs at the AT-32 workload, which uses FIX-02. Main has the access fixture and the demo fixture only.
   - Options: A. plan a FIX-02 generator packet before packet 033. B. include the generator in packet 033.
   - Recommendation: A. FIX-02 also serves the performance tests of later increments.
   - Answer (2026-12-11, DEC-47.9): A. Plan a FIX-02 generator packet before packet 033.
9. **"Run the atomic I2 catalogue" has no packet.**
   - Facts: the Increment 2 row says "Run the atomic I2 catalogue". TEST-01 asks for atomic child cases with basis, setup, action, one expected outcome, source requirements and execution state. Main has no catalogue. Section 6 of this record works at the parent level.
   - Options: A. a docs packet derives the Increment 2 child cases from 06 and 03 before acceptance. B. a DEC accepts a parent-level record, such as section 6, for Increment 2.
   - Recommendation: A. The feature acceptance rule (C, TEST-01) counts child cases.
   - Answer (2026-12-11, DEC-47.10): A. A docs packet derives the Increment 2 atomic child cases (TEST-01) from 06 and 03 before acceptance.
10. **The Playwright results as acceptance evidence (OI-16).**
    - Facts: AT-108 evidence comes from the Playwright tests of packet 034. `make test` and the required check `test` do not run them. The `E2E` workflow runs them on push to `main` (DEC-39). The gate record, N-017 row, says "Open item OI-16 asks whether a smoke test result counts as gate evidence".
    - Options: A. a recorded `E2E` run on the acceptance commit counts as evidence. B. `E2E` becomes a required check (the open OI-16 question). C. a manual `make e2e-dev` run record counts.
    - Recommendation: A, with the run identifier in the acceptance record.
    - Answer (2026-12-11, DEC-47.11): A. A recorded `E2E` workflow run on the acceptance commit counts as acceptance evidence. The acceptance record gives the run identifier.
11. **One frame of more than 256 KiB goes alone in its own transaction (PR #76).**
    - Facts: DEC-45.12 sets the hand-off bound to 50 frames or 256 KiB for each transaction as P start values. Packet 033 measures them. Packet 027 sends a single frame of more than 256 KiB alone in one transaction (spec 027, "Decision log", 2026-12-10, round 3). Spec 027, "Risks and open items", says: "Open question for David". Live frames carry identifiers only (AC-27 rule 6).
    - Options in the documents: A. accept the behaviour as built, as a P detail of the start values. B. decide after packet 033 measures the bounds (DEC-45.12). The documents give no third option.
    - Recommendation: A now, and examine it again with the packet 033 measurement.
    - Answer (2026-12-11, DEC-47.12): A. The behaviour is a P detail of the DEC-45.12 start values. Packet 033 examines it again.
12. **The demo slice and Increment 2 delivery (DEC-37.16).**
    - Facts: DEC-37.16 says that packets 012 and 013 "count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass". DEC-42 and DEC-44 state "GATE-I2 passed (DEC-37)". Section 6 shows 8 of 44 tests at Pass. The section 2.4 live part is not built.
    - Options: A. apply the two conditions of DEC-37.16 as written. B. a DEC changes the conditions.
    - Recommendation: A.
    - Answer (2026-12-11, DEC-47.13): A. DEC-37.16 applies as written.
13. **The order of the remaining work.**
    - Facts: section 7.1 gives the build-plan order 028, 029, 030, 032, 033. Items 1, 3, 6, 8, 9 and 15 add work without a packet.
    - Options: A. plan the new packets before 033, because 033 is the last measurement. B. run them in parallel with 028–032.
    - Recommendation: B for the project-link, drag and test packets. A for FIX-02, because 033 needs it.
    - Answer (2026-12-11, DEC-47.14): A. All new packets come before packet 033. The live packets 028, 029, 030 and 032 keep their order.
14. **DEC-45 condition 2 names packet 031 for the connected-client test, but packet 031 merged without it.**
    - Facts: DEC-45, build-plan condition 2, says "Packet 031 must publish access-filtered invalidations in the transaction of the 90-day purge. Packet 031 must also test this on a connected client." Spec 025, "Risks and open items", says the same.
    - Facts: packet 031 publishes the events. `api/tests/test_notification_purge.py::test_purge_publishes_one_event_per_recipient` checks them on a hub listener, not on a client connection. Main has no subscriptions.
    - Facts: spec 031, "Follow-ups", moves "the end-to-end check of condition 2 on a connected browser inbox" to packets 028 and 032. No DEC records this move.
    - Options: A. a DEC records the move of the connected-client test to packets 028 and 032. B. a DEC accepts the hub listener test as the test on a connected client.
    - Recommendation: A. A client connection needs the subscriptions of packet 028.
    - Answer (2026-12-11, DEC-47.15): A. A DEC records the move of the connected-client test to packets 028 and 032.

15. **KX-06 and KX-07 parts without a packet.**
    - Facts: KX-06 asks for assignees and the owner and visibility notes before save in the task create form. `web/src/TaskForm.tsx` has neither on main (`docs/specs/013-demo-web.md:239`).
    - Facts: section 7.2 marks the KX-06 part as needed for Increment 2 acceptance. No packet closes it.
    - Facts: KX-07 "usable position" asks for the scroll position and the loaded pages on return to the board. Back to board restores the filters and the sort only (`docs/specs/024-my-tasks-filters.md:320`).
    - Facts: DEC-44.9 says that the KX-07 part waits, with no increment named.
    - Options for KX-06: A. plan a small web packet before Increment 2 acceptance. B. defer it with the four DEC-37.2 fields, through a DEC.
    - Options for KX-07: C. a DEC names the increment that delivers it. D. plan a packet before Increment 2 acceptance.
    - Recommendation: A for KX-06, because section 7.2 marks it as needed for Increment 2. C for KX-07, because DEC-44.9 already defers it.
    - Answer (2026-12-11, DEC-47.16 and DEC-47.17): A for KX-06, a small web packet before Increment 2 acceptance. C for KX-07, and Increment 3 delivers the usable position.

## 9. Follow-ups

This record changes no other file. A later packet can fix these stale or inconsistent statements:

1. `docs/reviews/gate-i2-evidence.md:97` and `:140`, N-017. Line 97 says "Two tabs, Forward and an account switch are not tested (AT-108)". Line 140 says "Two tabs, Forward and an account switch stay without browser evidence". Packet 034 (PR #71) now tests them.
2. `docs/reviews/gate-i2-evidence.md:411`–`:414`, section 8, item 10: the list names a CI job for `make e2e-dev`, Dependabot for `e2e/` and Playwright tests for AT-108 as open. Packets 016 and 034 and DEC-39 deliver them.
3. `docs/requirements/06-delivery-and-acceptance.md:182`, the DEC-38 note: "Other browsers and the AT-108 browser cases are open item OI-16". Packet 034 runs the AT-108 browser cases.
4. `docs/specs/025-live-updates-design.md:816`–`:817`, "Replacement gates": the R-002 and N-005 rows give "Increment 3" for the whole AT-101. DEC-45, build-plan condition 3, sets a later validation packet after the project-link packet.
5. `docs/specs/025-live-updates-design.md:661`–`:662`, packet 030: two "Migration:" lines, "none" and "`task.change_revision`".
6. `CLAUDE.md:52` lists the operator commands `admin-bootstrap`, `sessions-purge` and `dev-seed`. `README.md:565` also lists `notifications-purge` (packet 031). Spec 031, "Follow-ups", names this change.
7. `docs/test-plans/018-admin-screens.md:87` and `:92`: "The P downgrade after a warning waits for a decision" and "a decision for David". DEC-41.2 (2026-12-07) decided the refusal (`409 last_administrator`).
8. `docs/requirements/03-access-control.md:481`, AT-111: "P: The administrator audit also records the suspension and the downgrade." Under DEC-41.2 the service refuses this downgrade. `api/tests/test_users_api.py::test_last_administrator` checks that the refusal writes no audit row.
9. The job prompt of this packet says that packets 012 and 013 merged after GATE-I2.P passed. `git log` shows that they merged before DEC-37 (section 1.2). This is not a repository file. It is recorded here for the approver.
