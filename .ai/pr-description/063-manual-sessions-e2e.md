## Summary
- Packet 063 runs the checks of the manual sessions M1 to M5 and M7 of `docs/reviews/increment-2-manual-sessions.md` in Playwright. David chose it on 2026-12-18.
- The tests run on every `make e2e-dev` and in the `E2E` workflow. They are repeatable evidence. They do not replace the manual record, and they change no verdict.
- New Playwright project `manual-sessions`:
  - M1: keyboard only. Every element that gets the focus on a Tab shows the focus indicator. Counters prove no pointer press and no drag.
  - M2: single clicks, Up, Down, Top and Bottom, and no drag.
  - M3: 375 CSS pixels with the column selector, then four columns at 1280 CSS pixels.
  - M4: two users. A held drag of B does not change for 3 seconds after the live frame of A. The focus and the typed text stay. The polite status regions hold the announcements.
  - M5: held requests (3 seconds), stubbed 403 answers, a real role change, conflicts with the live socket closed, and the board and search states.
  - M7: M1 and M2 again while user A changes the same board and task. M4 is a live session by definition.
- New Playwright project `axe`: axe-core scans eight screens against WCAG 2.2 A and AA. All scans found 0 violations. No rule is excluded.
- `@axe-core/playwright` 4.14.1 is an exact dev dependency of `e2e/`. It and `axe-core` 4.14.1 are MPL-2.0, unmodified, and in the runner image only.
- `e2e/run_e2e.py` passes the arguments after `--` to `playwright test`. `make e2e-dev` does not change.
- `docs/reviews/increment-2-manual-sessions.md` has the new section "Automated coverage (packet 063)".
- The runs found a focus loss after every keyboard reorder. `manual-m4-reorder-focus.spec.ts` holds the check as `test.fixme`. Refer to "Questions for David".
- No application code changes.

## Spec
- Spec: `docs/specs/063-manual-sessions-e2e.md`
- Test plan: `docs/test-plans/063-manual-sessions-e2e.md`
- PR draft path: `.ai/pr-description/063-manual-sessions-e2e.md`
- Requirements covered:
  - AT-31 (C / P) and AT-136 (C / P): automated checks of AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1 and AT-136.9
  - UX-01, SC-08, DEC-11, KX-07, KX-09 and KX-10: tested, not changed
  - DEC-47.7, DEC-38 and DEC-39: kept.

## Acceptance Criteria
- [x] AC1: `manual-m1-keyboard.spec.ts` completes M1 by keyboard only, with the focus indicator on every Tab. The date fields are the one exception, and the run records them. The pointer and drag counters stay at 0.
- [x] AC2: `manual-m2-pointer.spec.ts` completes M2 with single clicks. Up, Down, Top and Bottom give the expected order and announcement. No drag starts.
- [x] AC3: `manual-m3-narrow.spec.ts` completes M3 at 375 CSS pixels by keyboard, and 1280 CSS pixels show four columns.
- [x] AC4: `manual-m4-live.spec.ts` checks the held drag, the drop, the focus after remote changes, the polite announcements and the editor. The focus after the own reorder of B is recorded, and `manual-m4-reorder-focus.spec.ts` holds that check as `test.fixme`.
- [x] AC5: `manual-m5-held.spec.ts`: the pending state holds for 3 seconds with no confirmation for six actions. Then the confirmation shows. A second drag sends no request.
- [x] AC6: `manual-m5-denied.spec.ts`: a stubbed 403 gives the message of each of the six actions. The server state does not change.
- [x] AC7: `manual-m5-access.spec.ts`: the role change closes the open board with the access message and no write control. The role goes back, and a reload shows the write controls.
- [x] AC8: `manual-m5-conflict.spec.ts`: with the live socket closed and no board read of B, the pending state holds for 3 seconds. Then the exact conflict message shows for four actions.
- [x] AC9: `manual-m5-states.spec.ts` shows the five board and search states.
- [x] AC10: the two M7 tests complete while A changes the same board and task. B keeps its focus.
- [x] AC11: `axe-scan.spec.ts` scans eight screens with the WCAG 2.2 A and AA tags. `EXCLUDED_RULES` is empty.
- [x] AC12: the exact pin of `@axe-core/playwright` 4.14.1, the pin test and the licence record.
- [x] AC13: the runner passes the arguments after `--`. `make e2e-dev` passes none. `--clean` with arguments stops with exit code 2.
- [x] AC14: the section "Automated coverage (packet 063)" maps each session to its test file. No verdict changes.
- [x] AC15: the checks below pass. The PR draft reports the run times.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - One new dev dependency, `@axe-core/playwright` 4.14.1 with `axe-core` 4.14.1, pinned exactly with integrity hashes. Both are MPL-2.0. They are in the runner image only. `npm --prefix e2e audit` finds 0 vulnerabilities.
  - The runner passes the Playwright arguments as list items to `docker run`, with no shell.
  - The access-loss test changes the role of the synthetic Contributor user on the throwaway stack only, and sets it back in a `finally` block.
  - The stubbed 403 is a browser-side answer. It proves the messages, not the server rule.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- [x] `UV_NO_SYNC=1 make e2e-dev`
- Results:
  - `make lint`: ruff, ruff format (669 files), mypy (363 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3876 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit reports no issue. pip-audit finds no known vulnerability. `npm audit` finds 0 vulnerabilities in `web/` and in `e2e/`.
  - `make precommit`: ruff and ruff-format pass.
  - `make e2e-dev` (final run): 79 passed, 1 skipped (the `test.fixme` case), 0 failed. Playwright 7.3 minutes, the whole run 8 min 23 s.
  - Run time: before the packet (main `8eb6ac7`), 46 passed in 3.6 minutes of Playwright, 6 min 13 s for the whole run. The new specs add 3.7 minutes of Playwright time, under the 5-minute limit of the brief.
  - Flakes: the new projects ran 5 times in a row on one stack (`--repeat-each 5`, retries 0). 169 passed, 5 skipped (the `test.fixme` case), 0 failed, 0 flaky. 14.3 minutes of Playwright.
  - Earlier repeat runs found two races of the tests, and both are fixed. A key press or click during the background reload after an own live frame was ignored (M3, then page A of M4). The tests now wait for that reload.
  - One repeat run was killed (exit 137) by the cleanup of a parallel `make e2e-dev` in another worktree. It had no failed test. The rerun above is the evidence.
  - axe-core, final run, all as `contributor`. Each screen gives the violations and the rules that passed:
    - project list 0 (24), project form 0 (25)
    - board at 1280 CSS pixels 0 (27), board at 375 CSS pixels 0 (27)
    - task page 0 (28), My tasks 0 (25), search 0 (24), inbox 0 (27).
  - No rule is excluded. The 40 scans of the repeat run also found 0 violations.
  - `make e2e-clean` after the runs: nothing remains.
  - The STE check of each changed Markdown file finds 0 errors.
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- A keyboard reorder loses the focus (AT-31.4 step 9, AT-31.7 step 4).
  - Every run lost the focus after Up, Down, Top and Bottom by keyboard, at 1280 and at 375 CSS pixels.
  - Likely cause: during its own write, the board sets `disabled` on every card button, also on the focused one. Chromium takes the focus away from a disabled element. Background work uses `aria-disabled` and keeps the focus.
  - jsdom keeps the focus, so the Vitest cases do not show it. The manual run passed these steps.
  - Recommendation: a fix packet keeps the focused control focusable during the write. Spec 063, question 1, gives the options.
- A native date field of the project form shows the segment highlight of the browser, not the 3-pixel outline of the page. Recommendation: one CSS rule for `input[type="date"]:focus-within`.
- After "Create" of the project form, a "Move to" that moves the card and "Save" of the task editor, the focus is on the page. Recommendation: move it to a defined control on the project form, as the task create form does.

## Open risks
- The tests run in Chromium only (DEC-38). Firefox and Safari can handle the focus of a disabled button differently.
- A parallel `make e2e-clean` removes every `pm-app-e2e-*` project, also a running one. One repeat run of this packet was killed that way by the run of another worktree. The rerun is the evidence.
- The 3-second observation windows add about 1 minute to each run.
- axe-core finds only a part of the WCAG faults. The scans run as `contributor` only.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
