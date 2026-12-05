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
| Pass | The test ran the case as the spec states it, and every check of the case held |
| Partial | The test ran the case. Some checks held. At least one check held only under a condition that the record names |
| Fail | The test ran the case, and a check did not hold |
| Not run | The test did not run the case |

### 1.2 What ran

- The writer: one task for each connection. Immediately before the hand-off, it opens a short READ COMMITTED transaction and runs `SELECT value FROM disclosure_revision FOR SHARE`. Then it checks the entitlement, appends the frame to the socket stand-in while it still holds the row, and commits. A failed check or a check that cannot run drops the frame.
- The entitlement: the real `pm` code of packet 008, called read-only. It runs `load_actor()`, then `visible_projects(actor)` for the project, then `authorize(actor, "project.board.read", record)`. No file under `api/src/pm` changed.
- The database: the `pm` schema at Alembic head (revisions 0001-0003), the packet 010 outbox and relay tables and the Procrastinate schema. The packet 010 access stand-ins are dropped, so the real `disclosure_revision` row is the only revision row.
- The writers connect as a runtime role with only the grants of the `pm` migrations. `FOR SHARE` works with the `UPDATE` grant of revision 0003.
- The access change stand-in follows ARCHITECTURE.md 4.5 in one transaction. First `UPDATE disclosure_revision SET value = value + 1`. Then the change, for example the grant removal. Then the `access.changed` outbox event under the outbox lock.
- The recipients: Contributors with a direct grant to one restricted project. Each one subscribes to `project-board:{id}`.

## 2. Environment

| Item | Value |
|---|---|
| Host | pvectaidev: Ubuntu 26.04.1 LTS, kernel 7.0.14-19-pve, 4 vCPU, 8 GB RAM. Other jobs ran on this host during the run |
| Docker | Engine 29.10.0 |
| PostgreSQL | 17.12 (`postgres:17.12` pinned by digest) in testcontainers, with TLS (`sslmode=require`), `max_connections=300`. Access through Docker port mapping |
| Python | 3.14.10. All writers, the hub and the access changes run in one asyncio event loop in the test process. The relay of case g is a separate process |
| Libraries | psycopg 3.3.9, psycopg-pool 3.3.3, SQLAlchemy 2.1.9, Alembic 1.20.1, Procrastinate 3.12.0, testcontainers 4.15.0, pytest-asyncio 1.5.0 |
| Commit | `69d83c1` (`69d83c1c39fcae79be442f2d2e09be0bfbf8790b`). The point 11 code and tests are the same as in the final commit of the packet |
| Run | `make spike-0008` on 2026-12-05, 19:28-19:36 UTC. 31 tests passed and 1 strict expected failure (xfail) in 440 seconds. Point 11 is 12 of the 31 tests. Point 11 alone (`make spike-0008-v11`) took 152 seconds in an earlier run with the same defaults |
| Packet 010 points in the same run | The same results as `docs/reviews/adr-0008-spike.md`: points 1-7 and 9 Pass in `summary.json`, point 8 Fail with the strict XFAIL, point 10 Fail |
| Repetition counts | 30 connections and a pool of 30. Case d: 5 repetitions of 400 frames and 10 revocations. Case e: up to 5 repetitions, stop at the first violation. Case f: 100 frames for each run, batch size 10, paced run of 50 frames. Case g: 5 revocations. Lock timeout of the check: 1 second |

## 3. Results

| Case | What ran | Measured numbers | Result | Test | Limits of the evidence |
|---|---|---|---|---|---|
| a. Revocation first | The revocation committed. Then 4 frames went to the revoked user and to a control user who kept the grant | 4 of 4 frames dropped for the revoked user. 4 of 4 delivered to the control user. Each check read revision 2, the revision of the revocation | Pass | `spikes/adr-0008/tests/test_v11_check_before_send.py::test_case_a_revocation_first_drops_frame` | Socket stand-in. One project board topic |
| b. Row held first | The writer checked a frame and paused before the hand-off, with the row held. The test started the revocation and waited until `pg_stat_activity` showed it in a lock wait, blocked by the writer's backend (`pg_blocking_pids()`). Then the test released the writer | The revocation waited 7.8 ms in total, 5.08 ms of it after the release. The frame was handed over 5.05 ms before the revocation took the row, and it arrived (the accepted boundary). The next frame was dropped | Pass | `test_case_b_held_row_delays_revocation` | The wait is short because the pause is short. A real socket write after the hand-off is outside the check, as the accepted boundary states |
| c. Check cannot run | Variant 1: `pg_terminate_backend()` on the writer's connection while it held the row. Variant 2: another session held the row with `UPDATE`, so the check reached its lock timeout | Variant 1: dropped with `AdminShutdown`. Variant 2: dropped with `LockNotAvailable` after 1,002 ms. After each variant, the writer task was alive and the next frame arrived on a new connection | Pass | `test_case_c_check_cannot_run` | A network hang with no server response was not tested. The writer relies on the server-side lock and statement timeouts and on the connect timeout |
| d. Race loop | 30 writers. A producer fanned out frames to all 30 with a mean gap of 5 ms. Revocations committed at random points. Five repetitions, re-granted before each | 60,000 frames, 50 revocations in 102.7 seconds. 56,224 delivered, 3,776 dropped, 0 errors. Offered 2,173 checks per second, served 587 checks per second, so frames queued (longest queue 307). Violations: 0 checked after the commit, 0 handed over after the commit, 0 handed over after the revocation took the row, 0 delivered with the revocation's revision. 1,899 frames arrived while a revocation waited (the accepted boundary). 1,580 frames that were queued before a revocation started were dropped at hand-off. Revocation lock wait: p50 1.4 ms, p95 7,054 ms, maximum 18,481 ms | Pass | `test_case_d_race_loop` | The in-process hand-off follows the check within microseconds. Mutations M1 and M2 (section 4) pass the first two criteria of this case. The lock wait describes an overloaded hub. Refer to section 3.1, item 1 |
| e. v0.5 design | The same race loop with the `observed` writer mode: it reuses the entitlement result while the revision that the hub observed is unchanged. A poller reads the revision every second. No `FOR SHARE` | Violation found in repetition 1 of 5. 12,000 frames, 10 revocations. 832 frames were checked after the revocation commit and delivered. The first examples arrived 4.5 to 31 ms after the commit | Pass | `test_case_e_observed_revision_race_loop` | Pass means that the race loop can see the difference. The stand-in polls every second. A notification-driven v0.5 hub has a smaller window, but the same kind of violation |
| f. Cost | Check time from the start of the check to the commit, including the pool checkout. Three runs: 1 connection, 30 connections with 1 frame for each transaction, 30 connections with batches of 10 queued frames. A fourth run measured the revocation lock wait at 5 events per second | 1 connection: p50 7.43 ms, p95 10.91 ms. 30 connections, 1 frame: p50 48.5 ms, p95 59.16 ms for each frame. 30 connections, batch of 10: p50 4.72 ms, p95 5.83 ms for each frame, and p50 47.21 ms, p95 58.31 ms for each transaction. Paced run: 1,500 frames, 5 revocations, longest queue 1, revocation lock wait p50 1.16 ms, p95 51.04 ms, maximum 63.42 ms, 0 violations | Pass | `test_case_f_check_cost` | No numeric target exists in the documents. Pass means measured with no failed check. With 30 connections, the time is mostly the one Python event loop of the test, not PostgreSQL. A check makes 5 round trips: begin, lock, actor, project, commit |
| g. Closure | `access.changed` went through the outbox, the packet 010 relay and `LISTEN/NOTIFY` to the hub. The hub re-checked the subscriptions of the affected user with the real entitlement and closed them | Commit to closure for 5 revocations: 16.3, 12.2, 14.2, 12.8 and 12.6 ms (maximum 16.34 ms) against the 5-second value (P). A frame queued for each closed subscription was dropped as closed. A later event reached only the open subscriptions | Pass | `test_case_g_closure_after_access_changed` | The closure path needs the relay. The independent `disclosure_changed` signal of ARCHITECTURE.md 6.4 is not built. Refer to the adversarial case "fan-out stopped" below |

Adversarial cases in the same module:

| Case | What ran | Outcome | Result | Test |
|---|---|---|---|---|
| Team route | The user had a direct grant and a team grant. The test removed the direct grant, then the team membership | Delivered after the direct grant removal (AC-27 rule 20). Dropped after the membership removal | Pass | `test_adversarial_team_route_keeps_frames` |
| Suspension | The access change suspended the user | Dropped | Pass | `test_adversarial_suspension_drops_frames` |
| Viewer downgrade | The access change made the user a Portfolio viewer. The grant stays, so the project stays visible | Dropped by `authorize(..., "project.board.read", ...)` (AC-02) | Pass | `test_adversarial_viewer_downgrade_drops_frames` |
| Batch boundary | Batch of 5 queued frames, paused before the hand-off. The revocation waited | All 5 arrived before the revocation took the row. The next 5 were dropped. Lock wait 16.18 ms | Pass | `test_adversarial_batch_boundary` |
| Fan-out stopped | The hub listened, but no relay ran. The revocation committed | 3 of 3 frames after the commit were dropped. The subscription did not close within 5 seconds | Pass | `test_adversarial_fan_out_stopped` |

### 3.1 Observations

These observations come from the runs. They are not results of a case.

1. **Access change lock wait under an overloaded hub.** In case d, the writers took `FOR SHARE` back to back, and frames queued. A waiting `UPDATE` does not stop new `FOR SHARE` lockers from joining the share lock. The access change then waited up to 18.5 seconds (p95 7.1 seconds). At 5 events per second (case f), the wait was p95 51 ms. No frame broke the boundary in either load. But ARCHITECTURE.md 4.5 states "an access change waits for in-flight writes (milliseconds)". It also gives a retry of 3 attempts on a lock timeout, then a `503`. Under an overloaded hub, an administrator's access change can therefore fail with `503`, and the frames continue under the old authority until the change commits.
2. **The check cost is mostly round trips.** One connection with no contention took p50 7.43 ms for 5 round trips through Docker port mapping and TLS. The batch mode divides the cost by the batch size. One transaction and one entitlement check serve all frames of one connection and project.
3. **Isolation level of the check.** The check runs in READ COMMITTED. `FOR SHARE` waits for a revocation that holds the row, and the next statements see the revocation. `pm.db.engine.read_snapshot()` uses REPEATABLE READ. We did not test the check in that mode.
4. **Closure depends on the relay in the spike.** Without the relay, the check before send drops every frame. This is the primary control of AC-27 rule 18. But the subscription stays open. AC-27 rule 18 states that the deadline also applies when the fan-out is slow or unavailable. ARCHITECTURE.md 6.4 gives the independent signal for this. The spike does not build it.

## 4. Adversarial design breaks

Each break is a temporary change to `spikes/adr-0008/spike0008/sendcheck.py`. We ran cases a-d and the batch case (case d with 2 repetitions of 200 frames), then restored the code. `git status` was clean after each break.

| Break | Change | Failing tests | Not detected by |
|---|---|---|---|
| M1 | The check runs `SELECT value FROM disclosure_revision` with no `FOR SHARE` | Case b: the revocation did not wait. Case c, variant 2: the frame arrived although another session held the row. Case d: 30 frames handed over after the revocation took the row. The batch case: the revocation did not wait | The brief criterion and the AT-102 criterion of case d |
| M2 | The writer hands the frame over after the transaction ends | Case b and the batch case: the revocation did not wait | Case d: no criterion found a frame |
| M3 | The writer delivers the frame when the check raises | Case c, variant 1: the frame arrived after the connection died | Not applicable |

The forced cases catch each break every time. The race loop alone catches M1 only with the design criterion. In one process, the hand-off follows the check within microseconds, so the window of M1 and M2 is too small for the clock criteria.

## 5. Findings that the results serve

This record changes no finding status. The approver records each status in `docs/reviews/gate-i2-evidence.md`.

| Finding | Results that serve it | What the results show |
|---|---|---|
| R-003 no defined release boundary at revocation | a, b, c, d, g and the adversarial cases | The release boundary of DEC-29.3 holds in the spike. A revocation that committed before the check stops every later frame. A check that holds the row makes the revocation wait until the hand-off. A check that cannot run drops the frame. No frame was handed over after the commit in 60,000 frames under concurrency. The closure took at most 16.34 ms through the relay. Limits: section 3.1, items 1 and 4 |
| N-001 observed revision is not committed revision | d, e | With the committed revision under `FOR SHARE`, the race loop found no violation. With an observed revision (the v0.5 design), the same loop found 832 frames delivered after the revocation commit in the first repetition |
| AT-102 (C / P), the later acceptance test | b, d, g, fan-out stopped | Component evidence for its three revocation points and the closure deadline (P: 5 seconds). AT-102 itself runs in Increment 2 against the real live hub and a real WebSocket |

## 6. Follow-ups

These items need a decision or a later packet. This packet does not change the documents.

1. R-003 and N-001: the approver decides whether point 11 is the foundation evidence of DEC-30.1 for these findings. The approver records the status in `docs/reviews/gate-i2-evidence.md` (rows R-003 and N-001). The DEC-37 docs packet can record this.
2. Access change under load (section 3.1, item 1). The approver decides whether ARCHITECTURE.md 4.5 needs a statement about this wait. Options:
   - Keep the design. The live workload test (R-038) measures the wait at the real load.
   - Use the batch mode, so that one transaction serves several queued frames.
   - Cap the check rate of the hub, or close a slow connection earlier (ARCHITECTURE.md 6.8, outbound queue).
   - Give the access change a longer lock timeout than the protected writes.
3. Isolation level (section 3.1, item 3). ARCHITECTURE.md 6.3 can state that the check runs in READ COMMITTED. The other option is a snapshot after the row lock.
4. The independent `disclosure_changed` signal of ARCHITECTURE.md 6.4 is P and not built. Increment 2 builds it with the live hub. AT-102 point 3 tests it.
5. The batch mode of ARCHITECTURE.md 6.3 works and keeps the boundary for the whole batch. Increment 2 can use it from the start.
6. AT-102 and AT-88 run in Increment 2 with a real WebSocket. They add the socket write after the hand-off, the network, and the closure message `subscription.closed`.
7. `docs/reviews/gate-i2-evidence.md`: the approver updates the rows R-003 and N-001 with this record.
