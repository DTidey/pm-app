## Summary

Spec: `docs/specs/141-i3-acceptance-rerun.md`

This packet reruns the Increment 3 catalogue on the new acceptance commit `ac06552` (merge of PR #204). It updates `docs/reviews/increment-3-catalogue-run.md` (new section 10) and `docs/reviews/increment-3-acceptance.md` (new section 11, and section 10 on what still blocks the rule). The `c702e18` results stay as the first run. This packet decides nothing. Acceptance is the decision of David. A later DEC packet records it.

Results on `ac06552`, 671 cases of 57 parents:

| State | `ac06552` | `c702e18` (548 cases) |
|---|---|---|
| Pass | 608 | 453 (with the five manual cases of packet 140) |
| Fail | 0 | 0 |
| Manual pending | 0 | 0 |
| Gap | 2 | 95 |
| Deferred | 0 | 0 |
| `E2E` evidence open | 61 | Not used |

- Every local run passed: pytest 5,474, Vitest 1,584, the build, the no-eval check and Playwright 143 of 143.
- `CI` run 52363998563 on `ac06552`: success. `E2E` run 52363998527 on `ac06552`: failure, exit code 2 in "Browser smoke test". Its log needs a sign-in, so the failed test is not known. The 61 cases that cite a Playwright test wait for it (DEC-47.11).
- AT-130.11 and AT-130.13 are Gap. Their evidence is a quiet-host run of `make measure-at130`. No quiet-host run took place. A shared-host run `5f11366f10ce` on `ac06552` gave a valid sample with both change kinds, whole sample p95 781.5 ms, pass. It is evidence only.

Security review disposition: no meaningful security impact. The packet changes documentation only.

Acceptance criteria:

- [x] AC1: The run record has a section "Rerun on `ac06552`". It gives the run table with each run, its command and its result. It gives the new totals and the counts per catalogue section and per parent. It gives every case row that changed state or evidence, with a dated note.
- [x] AC2: A script gives each of the 671 cases one state: Pass, Fail, Manual pending, Gap or Deferred. A Playwright case that waits for an unreadable `E2E` result gets "`E2E` evidence open", with the reason. A script recounts every total. The totals match the tables of both records.
- [x] AC3: A script checks that every test citation of the current catalogue is in the pytest, Vitest and Playwright inventories of `ac06552`. A cited test that failed ran alone once, and the record gives both results.
- [x] AC4: The record gives the output of `git diff --stat 733ab54 ac06552 -- api web e2e tests`. The five manual cases stay Pass.
- [x] AC5: The acceptance record has a section "Rerun on `ac06552`". It evaluates the entry conditions and the feature acceptance rule again. It gives the deliverables that changed and the measurements that a later packet changed. It gives the state of Q1 to Q7, of items 9 to 32 and of N1 to N6.
- [x] AC6: Section 10 of the acceptance record says what still blocks the feature acceptance rule. It lists the items that David must still answer, each with options and a recommendation. The old text stays visible.
- [x] AC7: The record gives the state of `CI` run 52363998563 and `E2E` run 52363998527 as read. If a result was not read, the record says so.
- [x] AC8: The packet changes no file outside its scope. The Markdown files obey the documentation style of AGENTS.md. The checks `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev` and `validate_pr.py` pass.

AC2 note: this packet extends the five state values of the brief with one value, "`E2E` evidence open". 61 cases have it. Every cited test of these cases passed locally. The `E2E` run failed with an unknown test. AC3 note: no local test failed, so no test ran alone again. This packet did not read the failed `E2E` test, so it did not run it alone.

## Changes

- `docs/reviews/increment-3-catalogue-run.md`:
  - a header row for the rerun and one sentence at section 2
  - the new section 10: runs, inventories and citations, totals, and counts per section and per parent
  - in section 10, the cases that are not Pass, 146 changed rows and 123 new rows
- `docs/reviews/increment-3-acceptance.md`:
  - a header row for the rerun
  - section 10 splits into 10.1, the first run with its text unchanged, and 10.2, the rerun
  - the new section 11: runs, entry conditions and gates, the feature acceptance rule, deliverables and parents
  - in section 11, the measurements, the questions and open items, and the items for the approver
- New: the spec, the test plan, this PR draft, `docs/changelog/unreleased/141-i3-acceptance-rerun.md` and `log/141-i3-acceptance-rerun.md`.

## Tests

- Citation script: 666 cases hold 756 citations of 371 distinct tests (260 pytest tests, 94 Vitest titles, 17 Playwright tests). All are in the inventories of `ac06552`. Three quoted reading notes are not titles, and each cell also cites a real title.
- State script: 608 Pass, 0 Fail, 0 Manual pending, 2 Gap, 0 Deferred and 61 `E2E` evidence open, total 671. The per-section and per-parent tables sum to 671.
- `git diff --stat 733ab54 ac06552 -- api web e2e tests`: no output.
- `git diff origin/main -- docs/acceptance/ docs/requirements/ docs/adr/ .github/`: empty.

## Items for the approver

1. The `E2E` run on `ac06552` failed with an unknown test. Options: A. read the failed test in the job log. B. start the `E2E` workflow again on `ac06552`. C. a DEC accepts `E2E` run 52179645385 on `733ab54` (success, same code and tests). Recommendation: A, then B if needed.
2. AT-130.11 and AT-130.13 need the quiet-host AT-130 run. Options: A. a quiet-host `make measure-at130` run on `ac06552`. B. a DEC accepts the shared-host run `5f11366f10ce`. C. a DEC defers both cases. Recommendation: B, because the run is valid, complete and passes under load. Choose A if the quiet-host rule of 2026-12-27 stays.
3. Seven readings behind 18 Pass cases (items 9, 11, 15, 21, 24, 25 and 32). Recommendation: confirm each.
4. The `CI` run 52363998563 on `ac06552` succeeded. Recommendation: confirm it.
5. The catalogue header still says "Every case is Not run" (item N5). Recommendation: a one-line pointer in the acceptance DEC packet.

Section 11.8 of the acceptance record gives the facts and the options of each item.

## Not in this PR (Follow-ups)

- The failed test of `E2E` run 52363998527, and a new `E2E` run if needed.
- The quiet-host AT-130 run for AT-130.11 and AT-130.13, or a DEC that accepts run `5f11366f10ce`.
- The acceptance decision of David, in a later DEC packet.

## Checks

The packet adds only Markdown files. So the full `make test` and `make e2e-dev` runs of the catalogue run count as the checks of the final tree. The later edits changed only the Markdown of this packet.

Round 2 changed only Markdown. It ran `make lint`, `make changelog-check` and `validate_pr.py` again. The results of `make test`, `make security`, `make e2e-dev` and `make measure-at130` are from round 1.

- `make lint`: pass.
- `make test`: pass. pytest 5,474 passed in 26.2 minutes. Vitest 1,584 passed in 81 files. The web build and the no-eval check passed.
- `make security`: pass. Bandit, pip-audit and both npm audits found nothing.
- `make changelog-check`: pass, 77 fragment files.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 143 passed, 0 failed, in 13.4 minutes. Cleanup complete.
- `flock /dev/shm/pm-e2e.lock make measure-at130`: run `5f11366f10ce`, exit 0, valid sample, pass. Evidence only. Cleanup complete.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- GitHub on `ac06552`: `CI` run 52363998563 success. `E2E` run 52363998527 failure, test not known.
