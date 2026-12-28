# Packet 141: Increment 3 acceptance rerun

## 2026-12-28: commit and scope

- The worktree started from `ac06552` (merge of PR #204, packet 140). The packet adds only Markdown files, so each run on the worktree is a run on `ac06552`.
- The command `git diff --stat 733ab54 ac06552 -- api web e2e tests` gives no output. So the manual sessions of David on `733ab54` ran on the same code and tests as `ac06552`. The five manual cases stay Pass.
- The command `git log --first-parent --oneline c702e18..ac06552` lists 24 merges: PRs #181 to #204, packets 117 to 140.

## 2026-12-28: method

- The method of the run record, section 2, applies. The command `UV_NO_SYNC=1 make test` ran with `PYTHONPATH=api/src` and `PYTEST_ADDOPTS` for a JUnit report and a base folder in `/dev/shm/p141`. `flock /dev/shm/pm-e2e.lock make e2e-dev` ran in parallel.
- The packet 118 parse script was copied to `/dev/shm/p141/tools`. Two changes:
  - It now reads catalogue section 8 (AT-140 to AT-145). In packet 118, section 8 held the items without a parent test.
  - It also reads a Playwright inventory with `PM_E2E_MEASURE=at130`. Only that setting lists `e2e/tests/measure/at130.spec.ts`.
- The citation check flagged three quoted phrases that are not test titles: "Both tabs handle the control" (AT-107.17) and "can write" twice (AT-145.8). They are reading notes in the evidence cell. Each case also cites a real title, and that title is in the inventory.
- A new script, `render2.py`, gives each case its state and compares it with the section 9 rows of the run record on `c702e18`.

## 2026-12-28: AT-130.11 and AT-130.13

- The evidence cell of both cases says that the quiet-host run of the acceptance run gives the result. David Tidey confirmed this on 2026-12-27 (catalogue open item 7).
- The targets `make test` and `make e2e-dev` do not run `make measure-at130`. Other jobs run on this host at the same time, so no run of this packet is a quiet-host run.
- So both cases are Gap on `ac06552`. The cited unit tests of the tool pass. They prove the plan and the check of the sample, not the sample of a run. The record gives this as "Partial:".
- The acceptance record asks David how to close them (approver item).
- Packet 141 then ran `make measure-at130` once, after `make test` and `make e2e-dev`. Run `5f11366f10ce` gave a valid sample with no problem and a whole sample p95 of 781.5 ms. The load average was 5.0 at the start and 2.3 at the end, and other jobs can run on this host. So the record keeps both cases Gap and gives the run as evidence only.
- The approver item now recommends option B, a DEC that accepts this run. The run has both change kinds, and it passes under load. Option A stays for the case that David keeps the quiet-host rule.

## 2026-12-28: the `E2E` run on `ac06552`

- The `CI` run 52363998563 completed with success. The `E2E` run 52363998527 completed with failure, in the step "Browser smoke test", exit code 2.
- The check annotation names no test. The job log and the artifact `e2e-failure-52363998527-1` need a sign-in. This job has no permission for `gh run view`. So the failed test is not known.
- The state rules of the run record, section 3, make the `E2E` run part of the evidence of each Playwright case (DEC-47.11). A Pass needs it, and a Fail needs a failed cited test. Neither is known.
- So the 61 cases that cite a Playwright test get "`E2E` evidence open". The record does not guess. Spec AC2 names this value. It is one value added to the five of section 3. Run record section 10.4 gives the reason and the cases.
- The `E2E` run 52179645385 on `733ab54` completed with success. Only the Markdown files of packet 140 change between `733ab54` and `ac06552`. The approver item gives this as option C.
- The other 610 cases do not cite a Playwright test, or cite only the AT-130 measurement test.

## 2026-12-28: counts

- The script `render2.py` gives 608 Pass, 0 Fail, 0 Manual pending, 2 Gap, 0 Deferred and 61 `E2E` evidence open, total 671.
- Against the run record on `c702e18`:
  - 91 cases change from Gap to Pass.
  - 2 cases change from Gap to `E2E` evidence open, and 50 from Pass to `E2E` evidence open.
  - AT-60.8, AT-130.11 and AT-130.13 keep their state with a changed catalogue cell.
  - 123 cases are new.
- The five AT-31 manual rows differ in text only, because packet 140 wrote the session evidence into the run record. Their state and their evidence do not change, so the changed table leaves them out.
- The per-section table and the per-parent table each sum to 671.

## 2026-12-28: readings that stay open

- DEC-55, "Not changed", lists items 9, 11, 15, 21, 24, 25 and 32 as not answered. No later DEC or packet answers them. Their 18 cases stay Pass, and the approver item asks David to confirm them.

## 2026-12-28: round 2, factual fixes

- The citation script counts 756 citations of 371 distinct tests: 260 pytest tests, 94 Vitest titles and 17 Playwright tests. Round 1 named only the 756, next to the distinct counts.
- Run record section 10.1 now says that section 3 applies with one added value. The acceptance record, section 11.3, and the PR draft say the same.
- The first-parent log of `c702e18..ac06552` lists packets 117 to 140, packet 118 included. Section 11.1 of the acceptance record and the spec now say "117 to 140".
- The command `git diff --stat 288bd97 ac06552 -- api web/src e2e tests` lists 6 files of packets 137, 138 and 139. The note now names `web/src/queryDataTestSupport.ts` and packet 137.
- Found by the check of every other number: packet 137, not 138, gave AT-107.17 its cited title. The catalogue changed in 9 packets, not 5. The deliverable row of the custom field values also names packet 135, for AT-145.8.
