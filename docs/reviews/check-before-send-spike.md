# Check-before-send spike: results

| | |
|---|---|
| **Document** | `docs/reviews/check-before-send-spike.md` |
| **Date** | 2026-12-05 |
| **Packet** | `docs/specs/014-check-before-send-spike.md` |
| **Status** | Evidence for the approver. Not an approval |
| **Approver** | To record |

## 1. Purpose and scope

ARCHITECTURE.md 6.3 defines the "check before send" (C, DEC-29.3). ARCHITECTURE.md 16 (C, DEC-30.1) places it in the work that must finish before GATE-I2. This record gives the result of point 11 of the spike. Point 11 shows whether the design stops every frame for a recipient whose revocation committed before the check, in both orders, under real concurrency.

Point 11 is not an ADR-0008 validation point. It is a spike, not the production live hub. The code is in `spikes/adr-0008/`. The `pm` package does not import it. `docs/reviews/adr-0008-spike.md` records the packet 010 points. This record does not change it.

This record changes no requirement, marker, decision, ADR or finding status. The approver records these items.

### 1.1 Result values

| Result | Meaning in this record |
|---|---|
| Pass | The test ran the case as the spec states it. Every check of the case held. The positive controls show that the path under test ran |
| Partial | The test ran the case. Some checks held. At least one check held only under a condition that the record names |
| Fail | The test ran the case, and a check did not hold |
| Not run | The test did not run the case |

### 1.2 What ran

- The writer: one task for each connection. Immediately before the hand-off, it does these steps:
  1. It opens a short READ COMMITTED transaction.
  2. It runs `SELECT value FROM disclosure_revision FOR SHARE`.
  3. It checks the entitlement.
  4. It confirms in the same transaction that its session is alive (`SELECT value FROM disclosure_revision`).
  5. It appends the frame to the socket stand-in while it still holds the row.
  6. It commits.
- A failed check or confirmation drops the frame. A COMMIT that fails after the hand-off marks the frame `delivered_then_commit_failed`. The writer then closes every subscription of the connection.
- The entitlement: the real `pm` code of packet 008, called read-only. It runs `load_actor()`, then `visible_projects(actor)` for the project, then `authorize(actor, "project.board.read", record)`. No file under `api/src/pm` changed.
- The database: the `pm` schema at Alembic head (revisions 0001-0003), the packet 010 outbox and relay tables and the Procrastinate schema. The packet 010 access stand-ins are dropped, so the real `disclosure_revision` row is the only revision row.
- The writers connect as a runtime role with only the grants of the `pm` migrations. `FOR SHARE` works with the `UPDATE` grant of revision 0003.
- The access change stand-in follows ARCHITECTURE.md 4.5 in one transaction. First `UPDATE disclosure_revision SET value = value + 1`. Then the change, for example the grant removal. Then the `access.changed` outbox event under the outbox lock.
- The recipients: Contributors with a direct grant to one restricted project. Each one subscribes to `project-board:{id}`.

### 1.3 What the design closes and what it does not

A frame handed to a socket cannot be recalled. The design can only make sure that the row is held at the hand-off.

- Closed: a revocation that committed before the check. The check sees it (cases a and d).
- Closed: a revocation that starts while the writer holds the row. It waits until the hand-off and the COMMIT (cases b and d, and the batch case).
- Closed: a check that cannot run, and a writer backend that dies before the confirmation. The frame is dropped (cases c and h, variant 1).
- Not closed: a writer backend that dies after the confirmation reply and before the hand-off. PostgreSQL releases the row, and a revocation can commit first. The frame is then handed over after the commit (case h, variant 2). The window is the transit of one reply plus the client step to the hand-off. The failed COMMIT detects the frame afterwards, and the writer closes the connection's subscriptions. The client reloads through REST, which applies current access.
- Accepted boundary (C, DEC-29.3): a frame handed over before the revocation committed can still arrive. The spike socket is a list. A real socket adds a kernel buffer and the network after the hand-off.

The Pass results of cases a-d hold under one condition: the writer's session stays alive from the confirmation to the COMMIT. Case h tests the case where it does not.

## 2. Environment

| Item | Value |
|---|---|
| Host | pvectaidev: Ubuntu 26.04.1 LTS, kernel 7.0.14-19-pve, 4 vCPU, 8 GB RAM. Other jobs ran on this host during the run |
| Docker | Engine 29.10.0 |
| PostgreSQL | 17.12 (`postgres:17.12` pinned by digest) in testcontainers, with TLS (`sslmode=require`), `max_connections=300`. Access through Docker port mapping |
| Python | 3.14.10. All writers, the hub and the access changes run in one asyncio event loop in the test process. The relay of case g is a separate process |
| Libraries | psycopg 3.3.9, psycopg-pool 3.3.3, SQLAlchemy 2.1.9, Alembic 1.20.1, Procrastinate 3.12.0, testcontainers 4.15.0, pytest-asyncio 1.5.0 |
| Commit | `d89d74d` (review round 5) for the point 11 numbers. Later commits change only documents |
| Point 11 run (round 5, the numbers in section 3) | `make spike-0008-v11` on 2026-12-06, 09:25-09:28 UTC. 33 tests passed in 209 seconds: 14 case tests and 19 regressions. Module result Partial (case h) |
| Evidence format (round 4) | `v11.json` holds every violation of the four criteria in full, under `violations`. Each entry gives the criterion, the repetition, the full user and event IDs and the compared timing values. The file of the round 5 run is 1.7 MB |
| Evidence format (round 5) | The paced run of case f writes the same full summary as case d, with the four violation lists. Its aggregate count is `violations_total`. An aborted repetition is evaluated for violations against the revocations that committed. `partial_repetitions_evaluated` counts these repetitions |
| Full run (round 2, earlier measurement) | `make spike-0008` on 2026-12-05, 20:15-20:22 UTC, at commit `b241a7c`. 32 tests passed and 1 strict expected failure (xfail) in 421 seconds. Rounds 3, 4 and 5 did not re-run the full target |
| Packet 010 points (round 2 full run) | The same results as `docs/reviews/adr-0008-spike.md`: points 1-7 and 9 Pass in `summary.json`, point 8 Fail with the strict XFAIL, point 10 Fail |
| Repetition counts | 30 connections and a pool of 30. Case d: 5 repetitions of 400 frames and 10 revocations, plus one frame after each revocation. Case d2: 2 connections, 1 repetition of 20 frames and 1 revocation. Case e: up to 5 repetitions, stop at the first violation. Case f: 100 frames for each run, batch size 10, paced run of 50 frames. Case g: 5 revocations. Lock timeout of the check: 1 second |
| Bounds (round 3) | Access change: connect 10 seconds, each statement 60 seconds. One race repetition: 300 seconds. A breach is recorded as a Fail, never as a Pass |

## 3. Results

| Case | What ran | Measured numbers | Result | Test | Limits of the evidence |
|---|---|---|---|---|---|
| a. Revocation first | The revocation committed. Then 4 frames went to the revoked user and to a control user who kept the grant | 4 of 4 frames dropped for the revoked user. Each was checked after the commit and read revision 2, the revision of the revocation. 4 of 4 delivered to the control user | Pass | `spikes/adr-0008/tests/test_v11_check_before_send.py::test_case_a_revocation_first_drops_frame` | Socket stand-in. One project board topic. The condition of section 1.3 applies |
| b. Row held first | The writer checked and confirmed a frame, then paused immediately before the hand-off, with the row held. The test started the revocation and waited until `pg_stat_activity` showed it in a lock wait, blocked by the writer's backend (`pg_blocking_pids()`). Then the test released the writer | The revocation waited 7.96 ms in total, 5.13 ms of it after the release. The frame was handed over 5.09 ms before the revocation took the row, and it arrived (the accepted boundary). The next frame was dropped | Pass | `test_case_b_held_row_delays_revocation` | The wait is short because the pause is short. The condition of section 1.3 applies |
| c. Check cannot run | Variant 1: `pg_terminate_backend()` on the writer's connection while it held the row, before the entitlement check. Variant 2: another session held the row with `UPDATE`, so the check reached its lock timeout | Variant 1: dropped with `AdminShutdown`. Variant 2: dropped with `LockNotAvailable` after 1,002 ms. After each variant, the writer task was alive and the next frame arrived on a new connection | Pass | `test_case_c_check_cannot_run` | A network hang with no server response was not tested. The writer relies on the server-side lock and statement timeouts and on the connect timeout |
| d. Race loop | 30 writers. A producer fanned out frames to all 30 with a mean gap of 5 ms. Revocations committed at random points, and one more frame followed each revocation. Five repetitions, re-granted before each. The counts are validated before the run: at least 1 revocation and at least 1 control user | Refer to the list below this table | Pass | `test_case_d_race_loop` | The in-process hand-off follows the check within microseconds. Mutations M1 and M2 (section 4) pass the first two criteria of this case. The lock wait describes an overloaded hub (section 3.1, item 1). The condition of section 1.3 applies |
| d2. Minimal mixed race | The smallest supported race: 2 connections, 1 repetition of 20 frames, 1 revocation, 1 control user | 42 frames: 41 delivered, 1 dropped, 0 errors. 21 deliveries to the control user. The 1 frame of the revoked user that was checked after the commit was dropped. 0.3 seconds | Pass | `test_case_d_minimal_mixed_configuration` | One repetition with fixed seed 11. It shows that the coverage rules accept a minimal mixed run |
| e. v0.5 design | The same race loop with the `observed` writer mode: it reuses the entitlement result while the revision that the hub observed is unchanged. A poller reads the revision every second. No `FOR SHARE` | Violation found in repetition 1 of 5. 12,300 frames, 10 revocations, 0 errors, 8,200 control deliveries. 2,523 frames of revoked users were checked after the commit. 690 of them were delivered. They were checked 0.31 to 759 ms after the commit. `v11.json` lists all 2,093 violation entries: 690, 690, 713 and 0 for the four criteria | Pass | `test_case_e_observed_revision_race_loop` | Pass means that the race loop can see the difference. The stand-in polls every second. A notification-driven v0.5 hub has a smaller window, but the same kind of violation |
| f. Cost | Check time from the start of the check to the commit, including the pool checkout. 6 round trips: begin, lock, actor, project, confirmation, commit. Three runs: 1 connection, 30 connections with 1 frame for each transaction, 30 connections with batches of 10 queued frames. A fourth run measured the revocation lock wait at 5 events per second | 1 connection: p50 7.6 ms, p95 9.99 ms. 30 connections, 1 frame: p50 51.2 ms, p95 73.21 ms for each frame. 30 connections, batch of 10: p50 5.12 ms, p95 5.62 ms for each frame. For each transaction: p50 51.18 ms, p95 56.23 ms. Paced run: 1,650 frames, 5 revocations, 102 post-commit frames dropped, longest queue 2. Its four violation lists in `v11.json` are empty. Revocation lock wait in the paced run: p50 1.06 ms, p95 7.88 ms, maximum 9.53 ms | Pass | `test_case_f_check_cost` | No numeric target exists in the documents. Pass means measured, with the expected frame counts and no failed check. With 30 connections, the time is mostly the one Python event loop of the test, not PostgreSQL. Round 3 measured higher times (1 connection: p50 9.04 ms) while other jobs ran on the host |
| g. Closure | `access.changed` went through the outbox, the packet 010 relay and `LISTEN/NOTIFY` to the hub. The hub re-checked the subscriptions of the affected user with the real entitlement and closed them. Before each revocation, the writer paused before the row lock while two frames were queued for the open subscription | Commit to closure for 5 revocations: 12.6, 15.7, 13.8, 12.1 and 13.1 ms. The maximum of 15.66 ms is far below the 5-second value (P). The 10 frames queued while the subscription was open did not reach the socket. Each frame held by the writer was denied. Each queued frame was dropped as closed. A frame submitted after each closure was dropped as closed. A later event reached only the open subscriptions | Pass | `test_case_g_closure_after_access_changed` | The closure path needs the relay. The independent `disclosure_changed` signal of ARCHITECTURE.md 6.4 is not built. Refer to the adversarial case "fan-out stopped" below |
| h. Writer backend dies before the hand-off | The writer paused after its check. The test terminated its backend, so PostgreSQL released the row, and committed a revocation. Then it released the writer. Variant 1: pause before the confirmation. Variant 2: pause after the confirmation, immediately before the hand-off | Both revocations committed without waiting for the writer (lock wait 1.37 and 1.12 ms). Variant 1: the confirmation failed with `AdminShutdown`, the frame was dropped, and the next frame was denied. Variant 2: the frame was handed over 0.22 ms after the revocation commit. The COMMIT failed with `AdminShutdown`, the frame was marked `delivered_then_commit_failed`, and the writer closed the connection's subscriptions (`unconfirmed_handoff`) | Partial | `test_case_h_backend_dies_before_handoff` | Variant 2 forces the window with a pause. Without the pause, the window is the transit of one reply plus the client step. The spike cannot recall the frame, as no design can |

Case d, measured numbers (round 5):

- 61,500 frames, 50 revocations, in 121.5 seconds. No repetition was aborted.
- Outcomes: 57,368 delivered, 4,132 dropped, 0 errors, 0 `delivered_then_commit_failed`.
- Offered 2,077 checks per second, served 510 checks per second, so frames queued (longest queue 315).
- Coverage: 41,000 deliveries to users that the repetition did not revoke. Each of the 50 revocations had at least one frame of its user that the writer checked after the commit.
- The writer checked 4,111 frames of revoked users after their revocation commits. It dropped all 4,111.
- No frame of a revoked user reached the socket after its revocation commit. The four violation counts are each zero:
  - frames checked after the commit and delivered
  - frames handed over after the commit
  - frames handed over after the revocation took the row
  - frames delivered with the revocation's revision.
- `v11.json` holds the full list of each criterion. All four lists of case d are empty.
- 1,741 frames arrived while a revocation waited (the accepted boundary). 2,110 frames that were queued before a revocation started were dropped at hand-off.
- Revocation lock wait: p50 3.09 ms, p95 10,744 ms, maximum 22,553 ms.

These counts hold for the writer's own record of each hand-off. Case h shows that the confirmation does not prove that the row is still held at the hand-off.

Regressions (rounds 3, 4 and 5):

- The race configuration rejects zero repetitions, zero frames, zero revocations and a revocation count that leaves no control user. `SPIKE_V11_REVOKES=30`, `SPIKE_V11_REVOKES=0`, `SPIKE_V11_REPS=0` and `SPIKE_V11_FRAMES=0` each stop case d with a `ValueError`.
- The shared evaluator gives Partial, not Pass, for zero revocations, every user revoked, an always-deny run, zero frames and zero repetitions. An aborted repetition gives Fail.
- An access change behind a held row stops at its statement bound (`QueryCanceled`). A race repetition past its bound is recorded as an aborted repetition and gives Fail.
- Round 4: a synthetic race with 13 violations over the four criteria, one of them only after the row lock. `v11.json` holds every one, and each count equals its list length.
- Round 4: a revocation that fails with a database error ends the repetition with the original `QueryCanceled`. The producer is cancelled, and no race task is left.
- Round 5: the paced result of case f holds every violation of a synthetic race, and each count equals its list length.
- Round 5: revocation 1 commits, and a frame of that user is handed over after the commit. The entitlement is broken on purpose for this test. Then revocation 2 fails with `QueryCanceled`. The leak reaches the summary and the JSON, the verdict is Fail, and no race task is left.

Adversarial cases in the same module:

| Case | What ran | Outcome | Result | Test |
|---|---|---|---|---|
| Team route | The user had a direct grant and a team grant. The test removed the direct grant, then the team membership | Delivered after the direct grant removal (AC-27 rule 20). Dropped after the membership removal | Pass | `test_adversarial_team_route_keeps_frames` |
| Suspension | The access change suspended the user | Dropped | Pass | `test_adversarial_suspension_drops_frames` |
| Viewer downgrade | The access change made the user a Portfolio viewer. The grant stays, so the project stays visible | Dropped by `authorize(..., "project.board.read", ...)` (AC-02) | Pass | `test_adversarial_viewer_downgrade_drops_frames` |
| Batch boundary | Batch of 5 queued frames, paused before the hand-off. The revocation waited | All 5 arrived before the revocation took the row. The next 5 were dropped. Lock wait 8.8 ms | Pass | `test_adversarial_batch_boundary` |
| Fan-out stopped | The hub listened, but no relay ran. The revocation committed | No event reached the hub. 3 of 3 frames after the commit were dropped. The subscription did not close within 5 seconds | Pass | `test_adversarial_fan_out_stopped` |

In each adversarial case, a frame was delivered before the access change. The frame after the change was checked after the commit and read the new revision.

### 3.1 Observations

These observations come from the runs. They are not results of a case.

1. **Access change lock wait under an overloaded hub.** In case d, the writers took `FOR SHARE` back to back, and frames queued. A waiting `UPDATE` does not stop new `FOR SHARE` lockers from joining the share lock. The access change then waited up to 22.6 seconds (p95 10.7 seconds) in round 5. Earlier rounds measured up to 19.4 seconds (round 2), 25.8 seconds (round 3) and 14.6 seconds (round 4). At 5 events per second (case f), the wait was p95 7.9 ms in round 5. No frame broke the boundary in either load. But ARCHITECTURE.md 4.5 states "an access change waits for in-flight writes (milliseconds)". It also gives a retry of 3 attempts on a lock timeout, then a `503`. Under an overloaded hub, an administrator's access change can therefore fail with `503`, and the frames continue under the old authority until the change commits.
2. **The check cost is mostly round trips.** One connection with no contention made 6 round trips through Docker port mapping and TLS. It took p50 7.6 ms in round 5. Earlier rounds measured 7.21 ms, 9.04 ms and 7.47 ms. The batch mode divides the cost by the batch size. One transaction and one entitlement check serve all frames of one connection and project.
3. **Isolation level of the check.** The check runs in READ COMMITTED. `FOR SHARE` waits for a revocation that holds the row, and the next statements see the revocation. `pm.db.engine.read_snapshot()` uses REPEATABLE READ. We did not test the check in that mode.
4. **Closure depends on the relay in the spike.** Without the relay, the check before send drops every frame. This is the primary control of AC-27 rule 18. But the subscription stays open. AC-27 rule 18 states that the deadline also applies when the fan-out is slow or unavailable. ARCHITECTURE.md 6.4 gives the independent signal for this. The spike does not build it.
5. **A lost row lock is invisible to the client until it asks.** Round 1 handed a frame over after the backend died. No statement ran between the check and the hand-off. The confirmation closes this window up to its reply (case h). The last window is outside the database, so only the failed COMMIT can show it.

## 4. Adversarial design breaks

Each break is a temporary change to `spikes/adr-0008/spike0008/sendcheck.py`. In review round 2, we ran cases a, b, c, d (2 repetitions of 200 frames), h and the batch case against M1-M3. We ran case h against M4 and M5, and cases d and f against M6. We restored the code after each break and checked it against a saved copy.

| Break | Change | Failing tests | Not detected by |
|---|---|---|---|
| M1 | The check runs `SELECT value FROM disclosure_revision` with no `FOR SHARE` | Case b: the revocation did not wait. Case c, variant 2: the frame arrived although another session held the row. Case d: 25 frames handed over after the revocation took the row. The batch case: the revocation did not wait | The brief criterion and the AT-102 criterion of case d |
| M2 | The writer hands the frame over after the transaction ends | Case b: the revocation did not wait at `after_confirm`. Case h: the COMMIT had already succeeded, so the late frame stayed `delivered` | Case d: no criterion found a frame |
| M3 | The writer delivers the frame when the check raises | Case c, variant 1, and case h | Case d |
| M4 | No confirmation round trip (the round 1 code) | Case h, variant 1: the frame was handed over after the commit (`delivered_then_commit_failed`) instead of dropped | Not applicable |
| M5 | `_fail()` keeps `delivered` after a failed COMMIT | Case h, variant 2: `delivered` instead of `delivered_then_commit_failed` | Not applicable |
| M6 | The entitlement always denies | Case d: Partial, "control user got none". Case f: no frame delivered | Round 1 case d: it found zero violations and passed |

In review round 3, we broke the test support in three more ways. Each break is a temporary change to `spikes/adr-0008/tests/v11_support.py` or to the test module. We restored each file from a saved copy.

| Break | Change | Failing tests | Note |
|---|---|---|---|
| M7 | The evaluator does not check for a missing revocation or a missing control user | `test_regression_evaluator_refuses_a_vacuous_pass`, cases "zero-revocations" and "all-users-revoked" | The other regressions still passed |
| M8 | No bound on the whole race repetition | `test_regression_race_repetition_timeout_is_a_fail`, after 69 seconds | The 60-second access change bound stopped the repetition instead. It was recorded as "access change failed", also a Fail |
| M9 | No statement bound on the access change | `test_regression_access_change_wait_is_bounded`, with `TimeoutError` after 14 seconds | The first version of the regression hung until an outer timeout stopped it after 150 seconds. The regression now has its own 5-second bound |

In review round 4, we broke the evidence and the task handling in two more ways:

| Break | Change | Failing tests |
|---|---|---|
| M10 | The summary keeps only 2 violations of each criterion | `test_regression_every_violation_reaches_the_json` |
| M11 | `race_repetition` does not cancel its tasks on exit | `test_regression_failed_revocation_stops_the_producer`: the producer task was still running |

In review round 5, we broke the evidence of the paced run and of an aborted repetition:

| Break | Change | Failing tests |
|---|---|---|
| M12 | The paced result keeps only its counts, as in round 4 | `test_regression_paced_result_keeps_every_violation` and `test_regression_aborted_repetition_keeps_its_violations`: no `violations` key |
| M13 | An aborted repetition returns before the evaluation, as in round 4 | `test_regression_aborted_repetition_keeps_its_violations`: no partial repetition was evaluated |

The forced cases catch each break every time. The race loop alone catches M1 only with the design criterion, and M6 only with its coverage checks.

## 5. Findings that the results serve

This record changes no finding status. The approver records each status in `docs/reviews/gate-i2-evidence.md`.

| Finding | Results that serve it | What the results show |
|---|---|---|
| R-003 no defined release boundary at revocation | a, b, c, d, g, h and the adversarial cases | The release boundary of DEC-29.3 holds in the spike while the writer's session stays alive to the COMMIT. A revocation that committed before the check stops every later frame. A check that holds the row makes the revocation wait until the hand-off. A check that cannot run drops the frame. In case d (round 5, 61,500 frames), no frame of a revoked user reached the socket after its revocation commit. The writer dropped all 4,111 post-commit frames that it checked for revoked users. The closure took at most 15.66 ms through the relay. One window remains: a backend death after the confirmation reply lets one frame out after the commit (case h). It is detected afterwards and closes the connection. Limits: section 1.3 and section 3.1, items 1 and 4 |
| N-001 observed revision is not committed revision | d, e | With the committed revision under `FOR SHARE`, the race loop found no violation. With an observed revision (the v0.5 design), the same loop found 690 frames delivered after the revocation commit in the first repetition (round 5) |
| AT-102 (C / P), the later acceptance test | b, d, g, h, fan-out stopped | Component evidence for its three revocation points and the closure deadline (P: 5 seconds). AT-102 itself runs in Increment 2 against the real live hub and a real WebSocket |

## 6. Follow-ups

These items need a decision or a later packet. This packet does not change the documents.

1. R-003 and N-001: the approver decides whether point 11 is the foundation evidence of DEC-30.1 for these findings. The approver records the status in `docs/reviews/gate-i2-evidence.md` (rows R-003 and N-001). The DEC-37 docs packet can record this.
2. The window of case h, variant 2: the approver decides whether it is acceptable as part of the accepted boundary. ARCHITECTURE.md 6.3 can state three rules:
   - The writer confirms its session immediately before the hand-off.
   - A failed COMMIT after a hand-off closes the connection.
   - A backend death in the last reply window can let one identifier-only frame out after the commit.
3. Access change under load (section 3.1, item 1). The approver decides whether ARCHITECTURE.md 4.5 needs a statement about this wait. Options:
   - Keep the design. The live workload test (R-038) measures the wait at the real load.
   - Use the batch mode, so that one transaction serves several queued frames.
   - Cap the check rate of the hub, or close a slow connection earlier (ARCHITECTURE.md 6.8, outbound queue).
   - Give the access change a longer lock timeout than the protected writes.
4. Isolation level (section 3.1, item 3). ARCHITECTURE.md 6.3 can state that the check runs in READ COMMITTED. The other option is a snapshot after the row lock.
5. The independent `disclosure_changed` signal of ARCHITECTURE.md 6.4 is P and not built. Increment 2 builds it with the live hub. AT-102 point 3 tests it.
6. The batch mode of ARCHITECTURE.md 6.3 works and keeps the boundary for the whole batch. Increment 2 can use it from the start.
7. AT-102 and AT-88 run in Increment 2 with a real WebSocket. They add the socket write after the hand-off, the network, and the closure message `subscription.closed`.
8. `docs/reviews/gate-i2-evidence.md`: the approver updates the rows R-003 and N-001 with this record.
