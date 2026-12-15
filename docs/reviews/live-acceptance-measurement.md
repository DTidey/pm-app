# Live acceptance measurement (packet 033)

Status: the automated measurements ran once on 2026-12-15. The manual items (section 8) are not run. The run on the central PostgreSQL 17 instance is not run yet.

Spec: `docs/specs/033-live-measurement.md`. Test plan: `docs/test-plans/033-live-measurement.md`.

## 1. Purpose and scope

This record holds the Increment 2 live measurements of spec 025, "Build plan", section 033:

- AT-130 at the AT-32 workload, with client reconnects (C, the live update delivery row of 04-non-functional-and-operations)
- the outbox lock wait at the FIX-02 workload (C, DEC-37.10)
- the live workload test of ARCHITECTURE.md 6.8 with slow clients and a reconnect burst (P, R-038)
- the access-change wait at the workload (C, DEC-37.15)
- the manual items of AT-31 and the Increment 2 part of the UX-01 checklist (AT-136, DEC-47.7).

Not in this record:

- Exports do not exist yet. The part "with an export running" runs in Increment 6 (C, DEC-47.5). No run of this record had an export running.
- AT-130.11 to AT-130.13 (team boards, project pages and changes that affect two boards) wait for the pending decision Q3. Section 7 lists them as open.
- The WCAG 2.2 evaluation and the AT-31 screen sizes are final in Increment 7 (C, DEC-47.7).

## 2. Environment

| Item | Value |
|---|---|
| Host | One Linux host (kernel 7.0.14), 4 CPUs, 8 GB memory, Docker Engine 29.10.0. Other jobs ran on the host at the same time |
| Database | Throwaway only. No run used `pm_app_dev` or the shared PostgreSQL server |
| Central PostgreSQL 17 instance | Not run yet. DEC-37.10 asks for the outbox lock wait on the central instance. Section 6 gives the command |
| Data | FIX-02 at full size, generator of packet 046, seed 46: 350 accounts, 20 teams, 500 projects, 50,000 tasks, a largest board of 5,000 tasks |
| Workload | The 30 workload accounts of packet 046: Contributors `fix02-user-0006` to `fix02-user-0025` and Portfolio viewers `fix02-user-0056` to `fix02-user-0065` |
| Active user (P) | Assumption of spec 033: one request every 5 seconds on average (random think time from 2.5 to 7.5 seconds). Contributors read 70% and write 30% (move, reorder, title edit). Viewers read only. 60% of the requests of an account go to the board that it views. This is not a decision |

The two runs:

| Run | Command | Environment |
|---|---|---|
| E2E | `make measure-at130` | A throwaway stack of the `make e2e-dev` harness: `api-dev` (Uvicorn), `proxy-dev` (Nginx) and Dex. A PostgreSQL 17.12 test container with TLS (`sslmode=verify-full`) on the Compose network of the run. Chromium of Playwright 1.65.2 in the runner image. The workload driver ran on the host over HTTPS. All parts on the same host |
| API | `make measure-live` | The application in the tool process: HTTP through the ASGI interface, the live endpoint through a real Uvicorn socket (`--ws-max-size 16384`, as deployed). A PostgreSQL 17.12 test container with TLS (`sslmode=require`) in local Docker. The clients and the server share one process and one event loop |

## 3. AT-130: the live-update metric (E2E run)

### 3.1 Method

- Browser A (`fix02-user-0008`) and browser B (`fix02-user-0013`) are two workload Contributors that read the largest board. They have new sessions from the database. The other 28 workload accounts ran the workload from the host during the whole run.
- B viewed the largest board for the board changes, and a task page of that board for the task changes.
- A saved each change with `fetch` in its application page. The saved acknowledgement is the moment the successful answer reached the page of A (AT-130.9).
- The paint is the first animation frame in B after its document showed the change. A move shows when the card leaves the To Do column. A reorder shows when the card moves up in its column. A title edit shows when the task heading shows the new title.
- Both ends read `performance.timeOrigin + performance.now()` in their pages, on the same host.
- Each interval is the paint time minus the acknowledgement time. A paint before the acknowledgement counts as 0 ms (AT-130.5). No paint within 10 seconds counts as a miss over one second (AT-130.4). No request start, commit or frame time enters the interval (AT-130.10).
- The pass value is the nearest-rank 95th percentile of the whole sample, at most 1,000 ms. The tool applies it once (AT-130.1).
- Sample mix (spec 033, "Assumptions"). The documents fix no shares:

| Part | Changes |
|---|---|
| Project board, moves (To Do to In Progress) | 60 normal, 5 during a reconnect, 3 with a delayed request, 2 with a delayed response |
| Project board, reorders (to the top of To Do) | 30 normal |
| Task detail, title edits | 90 normal, 5 during a reconnect, 3 with a delayed request, 2 with a delayed response |

- A reconnect change: the test drops the live connection of B, then A saves. B reconnects after the client backoff and reloads its view (AT-130.7).
- A delayed request: the request of A waits 750 ms before it reaches the server (AT-130.10). A delayed response: the answer reaches A 750 ms after the server sent it, so B can paint first (AT-130.5).

### 3.2 Results

Run on 2026-12-15, run ID `fff716a24157`. The Playwright test passed in 3.5 minutes. The cleanup left no container, network, volume, image tag or folder.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Threshold | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 510.6 | 664.8 | 1,287.2 | 0 | p95 at most 1,000 ms | Pass |
| Save time, every change (AT-130.14) | 200 | 42.8 | 141.8 | 857.7 | 0 | p95 at most 1,000 ms (write response row) | Pass |

Breakdown of the same sample. These rows are not pass criteria:

| Part | n | p50 (ms) | p95 (ms) | Maximum (ms) |
|---|---|---|---|---|
| Moves (AT-130.2) | 70 | 571.2 | 1,253.3 | 1,287.2 |
| Reorders (AT-130.2) | 30 | 594.6 | 638.1 | 643.4 |
| Title edits (AT-130.3) | 100 | 321.4 | 375.7 | 1,101.7 |
| Normal changes | 180 | 375.7 | 629.9 | 664.8 |
| During a reconnect (AT-130.7) | 10 | 1,101.7 | 1,287.2 | 1,287.2 |
| Delayed request (AT-130.10) | 6 | 351.9 | 595.7 | 595.7 |
| Delayed response (AT-130.5) | 4 | 0.0 | 0.0 | 0.0 |
| Without the reconnect changes | 190 | 366.4 | 629.9 | 664.8 |
| Save time without the injected delays | 190 | 42.7 | 61.6 | 141.8 |

Other results:

- Completeness (AT-130.8): A saved 200 changes. The sample holds 200 entries, 200 paints and 0 misses. No write of A was refused.
- 0 ms (AT-130.5): 4 changes painted before the acknowledgement. All 4 are the delayed-response changes.
- Delayed save (AT-130.10): the delayed-request changes have intervals like the normal changes (p50 351.9 ms). The interval starts at the later acknowledgement, so the delay does not shorten it. The unit test `test_delayed_save_does_not_shorten_the_interval` shows the rule.
- Every change during a reconnect took more than one second (1,101.7 to 1,287.2 ms). The client waits at least 1 second before it reconnects (P, ARCHITECTURE.md 6.8). Section 9, question 1.
- The 10 reconnect changes are 5% of the sample. The p95 is the 190th of 200 values, so it is the largest normal value. With more than 5% reconnect changes, the p95 is more than one second.

Component timings, diagnostics only (AT-130.6). They are not pass criteria:

| Component | n | p50 (ms) | p95 (ms) | Maximum (ms) |
|---|---|---|---|---|
| Acknowledgement in A to the first event frame of B | 200 | 6.9 | 91.9 | 117.8 |
| First event frame of B to the paint in B | 200 | 500.2 | 612.1 | 1,265.4 |

- The frame time is the time that the test saw the frame on the routed socket of B. On the board, a workload change can send the first frame after the acknowledgement, so the board values are approximate.
- Most of the time after the frame is the 300 ms refetch debounce (C, DEC-31.4) and the column reload.
- The server summary lines (packet 027) of the run: 288 outbox lock waits in 3 minutes, maximum 3.7 ms.

The workload of the E2E run: 1,309 requests in 211 seconds (6.2 requests a second), 179 writes. 1,286 answers were `200`, 22 were `403` and 1 was `409`. The `403` and `409` answers are writes that the access and lifecycle rules or a concurrent change refused. The write response of the workload: p50 29.4 ms, p95 70.5 ms, maximum 84.1 ms.

## 4. Outbox lock wait (DEC-37.10, API run)

### 4.1 Method

- `publish()` already times `pg_advisory_xact_lock` for the summary line (packet 027). A test-only probe keeps every value. The value includes one database round trip.
- The `SELECT 1` round trip on the same pool: p50 0.3 ms, p95 0.4 ms, maximum 0.6 ms.
- The review trigger is a p95 of more than 50 ms (P). It is not a pass criterion.

### 4.2 Results

Run on 2026-12-15 at 21:13 UTC.

| Phase | Seconds | Lock waits | p50 (ms) | p95 (ms) | Maximum (ms) | Review trigger (50 ms) |
|---|---|---|---|---|---|---|
| Steady | 120.0 | 133 | 0.4 | 3.3 | 7.7 | Not reached |
| Slow clients | 60.1 | 77 | 0.5 | 4.4 | 10.0 | Not reached |
| Reconnect burst | 30.0 | 38 | 0.5 | 8.8 | 10.4 | Not reached |

- E2E run (section 3.2): the summary lines showed a maximum of 3.7 ms in 288 waits.
- Central PostgreSQL 17 instance: not run yet. DEC-37.10 names the central instance. A test container on the same host has a shorter round trip than the central instance.

## 5. Live workload test and access-change wait (R-038, DEC-37.15, API run)

### 5.1 Method

- One live connection for each workload account. A Contributor subscribes to two topics:
  - the largest board when it reads it (5 Contributors), else the first project of its list
  - its own `user` topic.
- A viewer has no topic (AC-21). Each client reloads the column or the task 300 ms after an event frame, with no user marker, as the web client does.
- An administrator (`fix02-user-0001`) changes the team memberships of spare Contributors (`fix02-user-0026` to `fix02-user-0050`) every 5 seconds: a removal, then the same membership again. Each change is an access change (ARCHITECTURE.md 4.5).
- The access-change wait is the time of the `disclosure_revision FOR UPDATE` lock of each access change (probe). The record also shows the whole request time.
- Phases after a 10-second warm-up:
  - steady: 120 seconds
  - slow clients: 60 seconds, with 10 extra connections on the largest board that never read after `hello` and `subscribe`
  - reconnect burst: every live connection closes at once. Then 100 connections open at once: the 30 workload connections and 70 more on Contributor sessions. Then 2 clients send a message of 17 KiB, and 2 clients send 30 messages at once.
- DEC-37.15 decides no value of a long wait. So the access-change rows have no threshold.

### 5.2 Results

| Phase | Requests | Writes | Write response p95 (ms) | Access changes | Lock wait p50 / p95 / max (ms) | Request p50 / p95 / max (ms) |
|---|---|---|---|---|---|---|
| Steady | 805 | 114 | 150.5 (max 301.8) | 24 | 0.6 / 5.7 / 6.7 | 24.0 / 169.1 / 233.0 |
| Slow clients | 402 | 67 | 128.6 (max 158.3) | 12 | 0.6 / 8.1 / 8.1 | 25.3 / 153.3 / 153.3 |
| Reconnect burst | 195 | 32 | 396.7 (max 432.5) | 6 | 0.6 / 26.5 / 26.5 | 34.2 / 415.7 / 415.7 |

- Every access change succeeded (`201` and `204`). No write got `503`. No lock timeout occurred.
- The write response stayed within the one-second target in every phase (pass).
- Refused workload writes: steady 13 (`403` 11, `409` 2), slow 11, burst 1. These are writes that the access and lifecycle rules or a concurrent change refused.
- Event frames received by the workload clients: steady 1,265, slow 690, burst 1,870.

R-038 limits:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Slow clients | 10 of 10 connected. All 10 closed during the phase, with the reason `disconnected`. None closed as `slow_client` | The workload holds and no write gets `503` | Pass |
| Reconnect burst | 100 of 100 connections reconnected and subscribed. Time to `subscribed`: p50 1,114.3 ms, p95 1,364.9 ms, maximum 1,378.9 ms | Every connection reconnects. No write gets `503` | Pass |
| Oversized message (17 KiB) | 2 of 2 connections closed | Each closes | Pass |
| Too many messages (30 at once) | 2 of 2 connections closed, reason `rate_limit` | Each closes | Pass |

Notes:

- The slow clients got few small frames. Their socket buffers took them, so no send of the hub stalled, and the hub had no reason to close them as `slow_client`. The probable closer is the WebSocket keepalive of Uvicorn: a ping every 20 seconds and a 20-second timeout, the defaults of the deployed command. A client that never reads never answers a ping. The stalled-send bound itself (DEC-45.12, DEC-47.12) has its proof in packet 027 (`api/tests/test_live_backpressure.py`). Follow-up 2.
- The oversized messages closed at the Uvicorn limit (`--ws-max-size 16384`) before the application saw them, so the application recorded `disconnected`.
- The burst values include the work of 100 clients in the same event loop as the server. The numbers are an upper bound for the server.

## 6. How to run the measurements again

- `make measure-at130`: the AT-130 run. Docker is necessary. It removes everything except `e2e/test-results/<run id>/`, which holds `at130-result.json` and `stack.log`. Run `make e2e-clean` after an interrupted run.
- `make measure-live`: the API run on a new test container.
- On another throwaway database, for example a database on the central PostgreSQL 17 instance (DEC-37.10):
  1. Create an empty database and migrate it with `migrate`.
  2. Load the data with `fixture-scale` (packet 046). The command refuses a database that is not empty and `pm_app_dev`.
  3. Run `make measure-live MEASURE_ARGS="--database-url <runtime role URL> --environment '<text for the record>'"`. The tool refuses `pm_app_dev` and a database without the 350 FIX-02 accounts.
- `make measure-at130` always uses its own test container.

## 7. Catalogue map

The 20 cases of packet 033 in `docs/acceptance/increment-2-catalogue.md`:

| Case | Evidence | Result |
|---|---|---|
| AT-130.1 | Section 3.2, whole sample | Pass: p95 664.8 ms |
| AT-130.2 | Section 3.2: 70 moves and 30 reorders | Present |
| AT-130.3 | Section 3.2: 100 title edits | Present |
| AT-130.4 | Section 3.1 rule. `test_missing_paint_is_a_miss` | 0 misses in the run |
| AT-130.5 | Section 3.1 rule. `test_paint_before_acknowledgement_is_zero` | 4 changes at 0 ms |
| AT-130.6 | Section 3.2, component timings | Diagnostics only |
| AT-130.7 | Section 3.2: 10 changes during a reconnect | Present |
| AT-130.8 | Section 3.2, completeness | 200 of 200 |
| AT-130.9 | Section 3.1 method | Acknowledgement in A to paint in B |
| AT-130.10 | Section 3.2: 6 delayed-request changes. `test_delayed_save_does_not_shorten_the_interval` | Not shortened |
| AT-130.14 | Section 3.2, save time | Pass: p95 141.8 ms |
| AT-31.1 | Manual item M1 | Not run |
| AT-31.2 | Manual item M2 | Not run |
| AT-31.4 | Manual item M3 | Not run |
| AT-31.7 | Manual item M4 | Not run |
| AT-136.1 | Manual item M5 | Not run |
| AT-136.8 | Manual item M6 | Not run |
| AT-136.9 | Manual item M7 | Not run |
| AT-136.10 | Manual item M8 | Not run |
| AT-136.29 | Manual item M9 | Not run |

Open cases, not built (pending decision Q3):

| Case | Expected outcome |
|---|---|
| AT-130.11 | The sample holds team board changes |
| AT-130.12 | The sample holds project page changes |
| AT-130.13 | The sample holds changes that affect two boards |

The catalogue state of each case stays "Not run" until the Increment 2 acceptance run (TEST-01). This record is the evidence for the automated cases.

## 8. Manual record (DEC-47.7)

David runs these sessions. Nobody has run them yet. No item is marked as run.

Set-up for every item:
- Use the local stack with the demo fixture (README, "Local stack" and "Demo slice"). The catalogue setup "MANUAL" names this stack.
- For the live parts, use two browsers or two browser profiles. Sign in as `owner` in browser A and as `contributor` in browser B. Both read the demo project "Website relaunch".
- Write each result as "Passed" or "Failed". Write the evidence: for example a screenshot name, a screen-reader log or a short note. Write the date as YYYY-MM-DD.
- A failed item gets a short description of the fault. Report it to the development team as a candidate fix packet.

### M1. AT-31.1: keyboard-only journey (C, DEC-11, SC-08)

Steps:
1. In browser B, put the pointer away. Use only Tab, Shift+Tab, Enter, Space and the arrow keys.
2. Open the project list. Create a project with "Create project". Save it.
3. Open the board of the new project. Create a task with "Create task". Save it.
4. Use "Move to" on the new card to move it to In Progress.
5. Open the task page from its title link. Change the title and save it.

Expected result: the journey completes without a pointer. The focus is always visible. Enter or Space activates each button and link in the browser (native key activation, test plan 047).

| Result | Evidence | Date |
|---|---|---|
| | | |

### M2. AT-31.2: simple-pointer journey (C, DEC-11, SC-08, KX-10)

Steps:
1. In browser B, use single clicks only. Do not drag.
2. Do the journey of M1: create a project, create a task, and change its status with "Move to".
3. Reorder a card with the Up, Down, "Move to top" and "Move to bottom" buttons.

Expected result: the journey completes without a drag.

| Result | Evidence | Date |
|---|---|---|
| | | |

### M3. AT-31.4: the narrow view by keyboard (C, KX-09)

Steps:
1. Make browser B narrow, for example 375 pixels wide, or use the device mode of the browser.
2. Open the board of "Website relaunch". The column selector with counts shows (AT-31.3, AT-31.8).
3. By keyboard only, use each control: "Create task", the filters, a task link, "Move to" and the reorder buttons.

Expected result: each control works by keyboard on the narrow view. Enter or Space activates it natively. The web tests check the focus and the attributes only (`web/src/BoardNarrow.test.tsx`).

| Result | Evidence | Date |
|---|---|---|
| | | |

### M4. AT-31.7: live announcements during a drag and during an edit (P, UX-01, R-051)

Steps:
1. Start a screen reader in browser B, for example NVDA, VoiceOver or Orca.
2. In browser B, open the board of "Website relaunch". Start a drag of a card with the pointer, and hold it.
3. In browser A, move another card on the same board. Release the drag in browser B after the change shows.
4. Repeat steps 2 and 3 with a keyboard reorder in browser B (the Up and Down buttons).
5. In browser B, open a task page. Open the editor and type in the title field.
6. In browser A, change the same task: its status, then its title.
7. Note what the screen reader says, and where the focus is, after each change of A.

Expected result: no session finds an announcement that moves the focus or interrupts the input. The drag continues. The text in the editor stays. The "Changed by" notice is announced politely.

| Result | Evidence | Date |
|---|---|---|
| | | |

### M5. AT-136.1: the C items of the UX-01 checklist (C, KX-07, KX-09, DEC-47.7)

The Increment 2 part of the checklist is the first usable slice and the board journeys (06, AT-136). Record a verdict for each C item.

Steps and expected results:

| Item | Steps | Expected result | Result | Evidence | Date |
|---|---|---|---|---|---|
| Task detail Save: pending | Edit a title on a slow network (the throttling of the browser tools) | "Saving." shows before the answer | | | |
| Task detail Save: saved | Save a change | "Saved." shows only after the answer | | | |
| Task detail Save: denied | Save as a user who lost access (an administrator removes the membership first) | The denied message shows. The text stays | | | |
| Task detail Save: conflict | Save after browser A changed the same task | The conflict state shows the current values. The text stays | | | |
| Move to: pending, saved, denied, conflict | Use "Move to" in the same four situations | Each state shows. A failure replaces the pending state | | | |
| Drag and drop: pending, saved, denied, conflict | Drag a card in the same four situations | Each state shows | | | |
| Reorder: pending, saved, denied, conflict | Use the reorder buttons in the same four situations | Each state shows | | | |
| Create task and create project: pending, saved, denied | Create in the same situations | Each state shows | | | |
| Empty column | Open a board with an empty column | The empty-column text shows | | | |
| No-match | Filter a column to no result | The no-match text differs from the empty-column text | | | |
| Loading failure | Stop the API, then open a board | The loading-failure message shows | | | |
| Denied | Open a board that the user cannot read | The denied message shows | | | |
| Search failure | Search while the API is stopped | The failure offers Try again | | | |

Expected result: each C item has a verdict, passed or failed, and evidence. The catalogue lists the web tests that already cover parts of these items (AT-136.2 to AT-136.7, AT-136.12 to AT-136.28). The manual verdict is the record that AT-136.1 asks for.

### M6. AT-136.8: moderated core journeys (P, UX-01, R-051)

Steps:
1. Invite first-time Contributors. Each works alone in a moderated session. Nobody helps them.
2. Each participant does the Increment 2 core journeys of UX-01:
   - create a task
   - move a card
   - reorder a card
   - find a task by display ID.
3. The comment, the project RAG update and the report download wait for later increments.

Expected result: each moderated core journey completes without help.

| Participant | Result | Evidence | Date |
|---|---|---|---|
| | | | |

### M7. AT-136.9: accessibility sessions with live updates (P, UX-01, R-051)

Steps:
1. Run the keyboard session (M1), the pointer session (M2) and the screen-reader session (M4) again, while browser A changes the same board and task.
2. Note every fault that stops the user.

Expected result: no session finds a blocking accessibility fault with live updates.

| Session | Result | Evidence | Date |
|---|---|---|---|
| Keyboard | | | |
| Pointer | | | |
| Screen reader | | | |

### M8. AT-136.10: the design-system item (P, UX-01, R-051)

Steps:
1. Open each screen of the journeys: project list, project form, board, task page, My tasks, search and the inbox.
2. Compare the typography, spacing, colours, buttons, forms, cards and dialogs with the shared components.

Expected result: the screens of the journeys use the shared design-system components.

| Result | Evidence | Date |
|---|---|---|
| | | |

### M9. AT-136.29: the review record (P, UX-01, R-051)

Steps:
1. After M6, write the number of participants here.

Expected result: the record states the number of participants.

| Number of participants | Result | Evidence | Date |
|---|---|---|---|
| | | | |

## 9. Questions for David

1. **Share of reconnect changes in the AT-130 sample.** The documents fix no share. Spec 033 uses 5%. The client waits at least 1 second before it reconnects (P), so every reconnect change takes more than one second. With more than 5%, the p95 fails. Options:
   - A. Confirm 5% as the share for Increment 2 acceptance (recommended). It passes with the measured values.
   - B. Name another share. A share above 5% fails until the first reconnect delay is shorter, for example 250 ms, in a fix packet.
2. **Active user for the workload (P).** The definition of an active user stays P (00-overview). This record uses one request every 5 seconds for each of the 30 accounts. Options:
   - A. Accept this assumption for Increment 2 (recommended).
   - B. Name another rate. The tools take it as a parameter in a later packet.

No measurement failed a threshold. No fault needs a fix packet.

## 10. Follow-ups

1. Run `make measure-live` on a throwaway database on the central PostgreSQL 17 instance (DEC-37.10), when OI-13 permits a connection. Add the numbers to section 4.
2. The slow clients closed through the Uvicorn keepalive, not through the hub rule. If the hand-off bounds (DEC-45.12) need a measurement at a real stall, a later packet can add a stress phase with large frames. Packet 027 already proves the bound.
3. The catalogue state of the automated AT-130 cases changes at the Increment 2 acceptance run (TEST-01).
4. Exports: run AT-130 again with an export running in Increment 6 (DEC-47.5).
5. AT-130.11 to AT-130.13 after the answer to Q3.
