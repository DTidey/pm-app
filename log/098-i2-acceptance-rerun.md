# Packet 098: Increment 2 acceptance rerun

## 2026-12-24: method

- The worktree started from `66f6ed9`. The packet changes no code or test, so each run is a run on `66f6ed9`.
- The shared `.venv` stayed unchanged. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=$PWD/api/src`. `npm ci` ran in `web/` and `e2e/` of the worktree.
- `make e2e-dev` ran under `flock /dev/shm/pm-e2e.lock`, in parallel with `make test`, to fit the 3-hour cap. The host load average was about 7.
- The inventories came from `pytest --collect-only`, `vitest list --json` and `playwright test --list`. `playwright test --list` needs `PM_E2E_BASE_URL`. A dummy value is enough for the list.
- A script applied the new states to the case rows. A second script checked every citation against the inventories. A third script compared the body of each test that the packet 060 record cites, on `9f15750` and on `66f6ed9`.

## 2026-12-24: state choices

- "Out of Increment 2" is a sixth state for the 7 cases of DEC-50.3, DEC-50.4 and DEC-50.5. "Deferred" means a DEC-37.2 deferral with four fields. These cases have no deferral fields. They leave the count.
- The four `test.fails` cases of packet 080 are Fail. Vitest reports them as passed, because the inner assertion fails as expected. The behaviour that the case asks for is missing, so a Pass or a Gap is wrong.
- AT-18.4 moved from Pass to Gap. Packet 077 changed `test_text_and_link_in_one_update` to assert `422 link_with_detail_change` for every combined text and link update, before the link check. The old test asserted the link check over the whole update. The brief says to stop when a requirement contradicts the code. AT-18 (C) asks that "the same authorisation check runs if the link is submitted within a general task update". The refusal is stricter: no text commits without the link check, and a denied request still gets the missing-task answer. So the packet reads it as a question of evidence, not a contradiction. It records a Gap and item 5 for David, and it does not stop.
- The manual results of DEC-50.8 count as Pass, as DEC-50.8 records them. The record states that they ran on `8eb6ac7`, before packet 064 changed the design system. Item 1 recommends to repeat M8 in the screen reader session.

## 2026-12-24: AT-130

- The packet did not rerun AT-130. It copied the numbers from the two result files in the checkout of David.
- Run `bf4f2c972f90` (85bf841): `pass` is null, problem "a delayed-response change did not paint before its acknowledgement". Packet 091 calls itself the fix packet of DEC-50.18 B.
- Run `2570a4ac191e` (c9395f6): pass, p95 618.7 ms.
- `git diff --stat c9395f6 66f6ed9`: 29 files of packet 097. None under `web/src/`, `e2e/` or `api/src/pm/live/`. Packet 097 changes the board read service, which the live reload calls. `resolve_fields()` returns before any query when the request has no custom field filter and no custom field sort. The measurement sends neither. So the record says that packet 097 does not touch the paint path, and it names the board read change.

## 2026-12-24: limits

- `gh` is denied, so the packet did not read `E2E` run 51535966591 and `CI` run 51535966795.
- The changed-test script compares test bodies only, not the helpers that they call. Four cited tests changed. The record explains each one.
- The packet did not repeat the scope review of packet 060 for the rows that did not change. Their tests are unchanged, so their scope is unchanged.

## 2026-12-24: e2e results

- The full `make e2e-dev` run: 118 passed, 2 failed, 11 skipped, at a load average of about 6 to 7 while `make test` ran.
- The two failures waited 20 seconds for a notice or an alert: the M2 pointer journey (step 4, Top) and the stubbed M5 drag denial. Both passed alone in a rerun at a load average of 4.5, in 6.3 and 3.0 seconds. The full run took 27.6 and 22.5 seconds. So the record treats them as load failures, and it gives both results.
- The first rerun command failed before any test: `run_e2e.py -- --project manual-sessions <files>` gave the file filters to `--project`. `--project=manual-sessions` fixed it.
- AT-31.2 and AT-136.1 keep their Pass, because DEC-50.8 records the manual sessions as their evidence. The run record states this exception to the rule of packet 060.
- The 11 skipped tests are the `test.fixme` cases of packet 063. They record spec 063, questions 1 to 5, which no DEC answers. The case outcomes do not depend on them, so the states stay. The review record adds item 7.

## 2026-12-24: review round 2 (PM-298 A)

- The PR draft said "6 current items". Section 8.3 has 7. Fixed. A check of the other counts of the PR draft, the log and the spec found two more mismatches in the PR draft. The section 10 summary left out item 7, and an open risk said that the packet 063 checks pass apart from M8. Both now match the record.
- The spec edge cases now state the manual-session rule of the run record, section 3.
- The claim "No open PR changes a state" was not checked in round 1. Hermes checked GitHub at 11:55 UTC: no PR was open, and PRs #161, #162 and #163 merged at 11:53 UTC. A read-only comparison of the cited tests on `66f6ed9` and `origin/main` found three changed tests (AT-01.5, AT-05.2, AT-88.6). Each change adds the `card_values` key of packet 102 or the project read of packet 099. Each test still asserts its case. No cited test is removed. So no state changes, and no item for the approver follows. The record stays on `66f6ed9`.
- The check scripts were scratch files in `/dev/shm/p98`, and they are not kept. The run record, section 2, gives the method to repeat the checks.
- Four sentences used "has merged or run". They now use the simple past.
- `make e2e-dev` ran alone under the lock: 120 passed, 0 failed, 11 skipped. The load average was 9.15 when the run waited for the lock, and 3.49 when it started. So AC9 is ticked.
- `make test` ran alone after the e2e run: pytest 5,058 passed in 35.1 minutes. Vitest 1,360 passed and 4 expected failures in 63 files. The build and the no-eval check passed. `make lint`, `make security` and `make changelog-check` pass.

## 2026-12-24: review round 3

- The review record, section 7.3, and the PR draft now state the limit of the merge check. It reads files only, and no test ran on `origin/main`.
- The test plan says that the scripts in `/dev/shm/p98` were scratch files and are not kept. It points to the run record, section 2, for the method. The last command no longer names a script. The logs in `/dev/shm/p98` are scratch files too.
- The test plan and the PR draft describe the style checks by the patterns that they look for.
- The review record, section 2.1, and the AT-31.2 and AT-136.1 rows give the clean full run of round 2. Both states stay Pass.
- A stricter length scan kept quoted text and read the case rows too. Round 2 replaced quoted titles before it counted, so it missed long sentences around them. The scan found 16 prose sentences of more than 25 words, with the AT-88.6 sentence. This round splits each one. The other long lines are lists of case IDs or of exact test titles. They are lists, not sentences.
- `make e2e-dev` ran alone: 120 passed, 0 failed, 11 skipped. The load average was 8.85 before the lock and 6.68 at the start.
- `make test` ran alone after it: exit 2. pytest 5,058 passed in 30.8 minutes. Vitest 1,359 passed, 4 expected failures and 1 failed in 63 files. The failure is `web/scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error". It hit the 5-second test timeout (5.6 s) at a load average of about 6. Run alone at a load average of 9.8, the file passed 6 of 6. The build and the no-eval check, which `make test` did not reach, passed when run alone. Round 2: `make test` passed. `make lint`, `make security` and `make changelog-check` pass.

## 2026-12-24: review round 4

- Two sentences joined a lead-in clause and the 22-word M4 test title. Each lead-in now ends with a full stop, and the path and title stand apart.
- A new scan counted code spans and quoted titles as words, and it did not end a sentence at a colon. It found 14 more sentences of more than 25 words, and this round splits each one.
- The remaining long lines are lists of case IDs, or two short sentences that the scan joins at a quoted full stop.
- `make test` ran alone at a load average of 2.45: pytest 5,058 passed, Vitest 1,360 passed and 4 expected failures, build and no-eval check passed. The round 3 timeout did not repeat.
- `make e2e-dev` ran alone after it at a load average of 7.23: 120 passed, 0 failed, 11 skipped.
- `make lint`, `make security` and `make changelog-check` pass.
