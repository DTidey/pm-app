## Summary

- Spec: `docs/specs/128-i2-acceptance-rerun.md`
- Test plan: `docs/test-plans/128-i2-acceptance-rerun.md`
- PR draft: `.ai/pr-description/128-i2-acceptance-rerun.md`
- Step 4 of section 10.5 of `docs/reviews/increment-2-acceptance.md`: a rerun of the 9 open Increment 2 cases.
- The new acceptance commit is `9a86c0d` (merge of PR #188). David approved the packet on 2026-12-26.
- Of 435 Increment 2 cases: 428 Pass, 0 Fail, 2 Manual pending, 1 Gap and 4 Deferred. On `66f6ed9`: 423 Pass, 4 Fail, 2 Manual pending, 3 Gap and 3 Deferred.
- Still blocking the feature acceptance rule: AT-31.7 and AT-136.9 (screen reader session) and AT-136.11 (Chromium only).
- This packet decides nothing. Acceptance is the decision of David.

## Changes

- `docs/reviews/increment-2-catalogue-run.md`: section 2.1 with the runs on `9a86c0d` and the regression check. New counts in section 4, a new column in section 5.1, sections 6.4 and 6.5, and the 9 changed rows of section 9. Each changed row starts with "Rerun on `9a86c0d`" and keeps its `66f6ed9` text.
- `docs/reviews/increment-2-acceptance.md`: new section 10.6 (what still blocks acceptance) and section 11, "Rerun on `9a86c0d`". Notes in sections 1, 3.3, 8.3 and 10.2 point to them.
- `docs/reviews/increment-2-manual-sessions.md`: the set-up for the screen reader rerun of M4 and M7 on `https://pm-demo.tidey.com`. It also gives the start state of M4 and the accessible names of the board controls. Every control that M4 names exists on `9a86c0d`, so no step changes.
- New spec, test plan, PR draft, changelog fragment and `log/128-i2-acceptance-rerun.md`.
- No change to code, tests, the catalogue, `docs/requirements/`, ADRs, DECs or `.github/`.

| Case | On `66f6ed9` | On `9a86c0d` | Evidence |
|---|---|---|---|
| AT-136.2, AT-136.20, AT-136.24 | Fail | Pass | `web/src/PendingFeedback.test.tsx` with no `test.fails` mark, and `web/src/BoardPending.test.tsx` (packet 105) |
| AT-136.3 | Fail | Pass | `web/src/PendingFeedback.test.tsx` "AT-136.3: ..." and the task-detail part (packet 105) |
| AT-136.11 | Gap | Gap | Partial: `e2e/tests/feedback-timing.spec.ts`, Chromium only. 40 samples, highest 32.0 ms, target 100 ms |
| AT-137.12 | Gap | Deferred | DEC-54.1 |
| AT-18.4 | Gap | Pass | DEC-54.2 and `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` |
| AT-31.7, AT-136.9 | Manual pending | Manual pending | No screen reader session after 2026-12-18 (DEC-50.8) |

## Acceptance criteria

- [x] AC1: The run record names the rerun commit `9a86c0d`. It gives the counts of `make test` and `make e2e-dev`, and `CI` run 51923294016 and `E2E` run 51923294090 with their result or "not read".
- [x] AC2: Each of the 9 cases has exactly one state on `9a86c0d`, with its evidence. AT-136.11 gives the measured numbers against the UX-01 target. The old state and evidence of `66f6ed9` stay visible in each changed row.
- [x] AC3: The totals and the counts per parent add up to 435 Increment 2 cases. The `66f6ed9` counts stay as a "before" column.
- [x] AC4: The regression check covers each test that the run record cites as Pass evidence. Each test is in the inventories of `9a86c0d` and passed in the runs. A renamed or moved test is cited by its real name. A failure is given with its result alone.
- [x] AC5: The review record has a section "Rerun on `9a86c0d`" with the new counts. Section 10 says what still blocks acceptance, with the options that the documents allow and a recommendation. The record decides nothing.
- [x] AC6: The manual sessions script has the screen reader steps of AT-31.7 (M4) and AT-136.9 (the M4 repeat of M7). Each control that a step names exists in the web source on `9a86c0d`. The script names the demo address `https://pm-demo.tidey.com`.
- [x] AC7: The packet changes no file outside its scope. The catalogue does not change. The Markdown follows the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` run, with their results reported. `.github/scripts/validate_pr.py` passes on the PR draft.

## Security review

- [x] Security considerations were reviewed and updated in the linked spec.
- [x] No meaningful security impact. The packet changes documents only. No run connected to `pm_app_dev` or `pm_app_demo`.

## Tests

- This packet changes no test. It reruns the existing tests on `9a86c0d`:
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`: 143 passed, 0 failed and 0 skipped of 143 tests, in 13.6 minutes. The 11 former `test.fixme` checks of packet 063 and the four AT-136.11 tests passed. Cleanup complete.
  - `UV_NO_SYNC=1 make test`: pytest 5,440 passed, 0 failed, in 26.3 minutes. Vitest 1,571 passed, 0 failed and no expected failure, in 80 files. The production build passed. "No eval or Function constructor in dist."
  - The AT-18.4 and AT-137.12 pytest tests alone: 2 passed.
- Citation check: all 523 citations of section 9 are in the inventories of `9a86c0d` (296 pytest, 152 Vitest, 75 Playwright). No cited test is renamed or moved.
- State count of section 9: 442 rows with no duplicate. 428 Pass, 2 Manual pending, 1 Gap, 4 Deferred and 7 Out of Increment 2.

## Items for the approver

Section 11.4 of `docs/reviews/increment-2-acceptance.md` gives facts, options and a recommendation for each item:
1. AT-31.7 and AT-136.9 wait for the screen reader session. Recommendation: David runs M4 and the M4 repeat of M7 on the demo, and M8 again.
2. AT-136.11 is measured in Chromium only. UX-01 applies the target on all supported browsers of 04, section 6.2. Recommendation: a DEC defers the Firefox and Safari part with the four DEC-37.2 fields.
3. The AT-130.1 evidence is the run on `c9395f6`. 11 later packets change the board paint path or the live hub, packet 105 included. Recommendation: a quiet-host `make measure-at130` run on the acceptance commit.
4. `CI` run 51923294016 and `E2E` run 51923294090 on `9a86c0d`: both succeeded (read with the public GitHub REST API on 2026-12-26). Recommendation: David confirms both results.

## Not in this PR (Follow-ups)

- The acceptance of Increment 2. A later DEC records it.
- The screen reader session and its results.
- `docs/reviews/increment-2-manual-sessions.md`, the note under the M5 held requests table, still says that no board test shows a pending indicator. Packet 105 made it stale. M5 is not part of the screen reader rerun.
- `docs/reviews/live-acceptance-measurement.md`, section 8, still waits for the manual results (section 9, item 9, of the review record).

## Checks

The branch starts at `9a86c0d` (origin/main).

- `make lint`: passed (ruff, ruff format, mypy with no issues in 513 files, import-linter 4 kept, tsc and ESLint).
- `make test`: pytest 5,440 passed, 0 failed, in 26.3 minutes. Vitest 1,571 passed, 0 failed and no expected failure, in 80 files. The production build passed. "No eval or Function constructor in dist."
- `make security`: passed. Bandit found nothing. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
- `make changelog-check`: passed (62 fragment files and the Unreleased section).
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 143 passed in 13.6 minutes, none skipped. Cleanup complete. `make e2e-clean` did not run, because the cleanup of the run reported that nothing remained, and the target removes the runs of parallel jobs too.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
