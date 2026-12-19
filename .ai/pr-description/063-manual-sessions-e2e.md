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
- Round 2 (Codex review of `db19ee3`, all ten findings fixed):
  - Denied writes: every matching write gets the stubbed 403. The page tries exactly one write, and the stored state of all six actions is checked.
  - Conflicts: B reads nothing until its write. The write carries the stale revision or column, and the server answers exactly 409. The controls work again afterwards.
  - Pending states: the card keeps its count of controls, and all are visible and disabled. An empty card never passes.
  - Focus on the page fails. Four focus losses of M1 are new `test.fixme` cases in `manual-m1-focus.spec.ts`.
  - M3 and the keyboard steps of M4 reach each control with Tab and use `page.keyboard` only.
  - Polite regions need no `aria-live` or `aria-live="polite"`. A MutationObserver proves each new announcement. The second announcement of M4 step 6 is a new `test.fixme` case in `manual-m4-announce.spec.ts`.
  - M7 checks the visible result of each change of A and the same focused or clicked element.
  - The inbox scan waits for a real assignment notification from the owner.
  - The choice of the team by pointer in M2 stays manual.
  - The pin test compares the lock file root with `e2e/package.json`.

## Spec
- Spec: `docs/specs/063-manual-sessions-e2e.md`
- Test plan: `docs/test-plans/063-manual-sessions-e2e.md`
- PR draft path: `.ai/pr-description/063-manual-sessions-e2e.md`
- Requirements covered:
  - AT-31 (C / P) and AT-136 (C / P): automated checks of AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1 and AT-136.9
  - UX-01, SC-08, DEC-11, KX-07, KX-09 and KX-10: tested, not changed
  - DEC-47.7, DEC-38 and DEC-39: kept.

## Acceptance Criteria
- [x] AC1: `manual-m1-keyboard.spec.ts` completes M1 by keyboard only, with the focus indicator on every Tab. The date fields are the one exception, and the run records them. The pointer and drag counters stay at 0. Focus on the page fails, and `manual-m1-focus.spec.ts` holds the four known losses as `test.fixme`.
- [x] AC2: `manual-m2-pointer.spec.ts` completes M2 with single clicks. Up, Down, Top and Bottom give the expected order and announcement. No drag starts. The team choice by pointer stays manual.
- [x] AC3: `manual-m3-narrow.spec.ts` completes M3 at 375 CSS pixels by keyboard, with each control reached by Tab. 1280 CSS pixels show four columns.
- [x] AC4: `manual-m4-live.spec.ts` checks the held drag, the drop, the focus after remote changes, the new polite announcements and the editor. `manual-m4-reorder-focus.spec.ts` and `manual-m4-announce.spec.ts` hold the two gaps as `test.fixme`.
- [x] AC5: `manual-m5-held.spec.ts`: the pending state holds for 3 seconds with no confirmation for six actions. The card keeps its controls, all visible and disabled. Then the confirmation shows. The page sends exactly one write.
- [x] AC6: `manual-m5-denied.spec.ts`: a stubbed 403 answers every matching write and gives the message of each of the six actions. The page tries one write. The stored state does not change for any of the six.
- [x] AC7: `manual-m5-access.spec.ts`: the role change closes the open board with the access message and no write control. The role goes back, and a reload shows the write controls.
- [x] AC8: `manual-m5-conflict.spec.ts`: the live socket is closed, B reads nothing before its write, and the write carries the stale value. The pending state holds for 3 seconds. Then the server answers 409 and the exact message shows for four actions. The controls work again.
- [x] AC9: `manual-m5-states.spec.ts` shows the five board and search states.
- [x] AC10: the two M7 tests complete while A changes the same board and task. B shows each result, and the same element keeps the focus or stays the clicked control.
- [x] AC11: `axe-scan.spec.ts` scans eight screens with the WCAG 2.2 A and AA tags. The inbox has a real notification. `EXCLUDED_RULES` is empty.
- [x] AC12: the exact pin of `@axe-core/playwright` 4.14.1, the pin test with the lock file root check, and the licence record.
- [x] AC13: the runner passes the arguments after `--`. `make e2e-dev` passes none. `--clean` with arguments stops with exit code 2.
- [x] AC14: the section "Automated coverage (packet 063)" maps each session to its test file and lists each gap. No verdict changes.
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
- Results (round 2):
  - `make lint`: ruff, ruff format (671 files), mypy (363 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3881 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit reports no issue. pip-audit finds no known vulnerability. `npm audit` finds 0 vulnerabilities in `web/` and in `e2e/`.
  - `make precommit`: ruff and ruff-format pass.
  - `make e2e-dev` (final run): 79 passed, 6 skipped (the six `test.fixme` cases), 0 failed. Playwright 9.6 minutes, the whole run 10 min 30 s.
  - Run time: before the packet (main `8eb6ac7`), 46 passed in 3.6 minutes of Playwright, 6 min 13 s for the whole run.
    - The measured increase is 6.0 minutes of Playwright time, above the 5-minute limit of the brief.
    - The host was busy with parallel e2e jobs (load average 8 to 11). The unchanged tests took 4.92 minutes, against 3.44 minutes in the run before the packet.
    - The new projects took 4.37 minutes, against 2.95 minutes in round 1. Round 2 adds a second user to the inbox scan, Tab navigation in M3 and more API reads.
  - Flakes: the projects `manual-sessions` and `axe` ran 5 times in a row on one stack (`--repeat-each 5`, retries 0). 169 passed, 30 skipped (six `test.fixme` cases, 5 times), 0 failed, 0 flaky. 17.2 minutes of Playwright.
  - Mutation checks: without the fixme, each of the four cases of `manual-m1-focus.spec.ts` failed with the focus on the page. `manual-m4-announce.spec.ts` failed at the second announcement.
  - axe-core, final run, all as `contributor`. Each screen gives the violations and the rules that passed:
    - project list 0 (24), project form 0 (25)
    - board at 1280 CSS pixels 0 (27), board at 375 CSS pixels 0 (27)
    - task page 0 (28), My tasks 0 (25), search 0 (24), inbox with one notification 0 (27).
  - No rule is excluded. The 40 scans of the repeat run also found 0 violations.
  - `make e2e-clean` after the runs: nothing remains. A parallel run of the packet 066 worktree was active at that moment, and the clean removed it too. Refer to "Open risks".
  - The STE check of each changed Markdown file finds 0 errors.
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- A keyboard reorder loses the focus (AT-31.4 step 9, AT-31.7 step 4).
  - Every run lost the focus after Up, Down, Top and Bottom by keyboard, at 1280 and at 375 CSS pixels.
  - Likely cause: during its own write, the board sets `disabled` on every card button, also on the focused one. Chromium takes the focus away from a disabled element. Background work uses `aria-disabled` and keeps the focus.
  - jsdom keeps the focus, so the Vitest cases do not show it. The manual run passed these steps.
  - Recommendation: a fix packet keeps the focused control focusable during the write. Spec 063, question 1, gives the options.
- A native date field of the project form shows the segment highlight of the browser, not the 3-pixel outline of the page. Recommendation: one CSS rule for `input[type="date"]:focus-within`.
- Four actions of M1 leave the focus on the page:
  - "Create project" and "Create" of the project form
  - a "Move to" that changes the column, and "Save" of the task editor.
  - Recommendation: a fix packet moves the focus to a defined control. `manual-m1-focus.spec.ts` holds the four checks as `test.fixme`.
- A second change of the same user is not announced again in the editor (M4 step 6). The text "Changed by owner." stays the same, so the status region does not change. Recommendation: a fix packet makes each change produce a new announcement. `manual-m4-announce.spec.ts` holds the check as `test.fixme`.
- After a 409 of Save, the page heading shows the title of A, and the form keeps the draft of B. The form shows no "Current values" list after a conflict. The test accepts the heading as "The current values are shown". Tell us if you want the list in the form too.

## Open risks
- The tests run in Chromium only (DEC-38). Firefox and Safari can handle the focus of a disabled button differently.
- A parallel `make e2e-clean` removes every `pm-app-e2e-*` project, also a running one. In round 1, a cleanup of another worktree killed one repeat run of this packet. In round 2, the final `make e2e-clean` of this packet removed a live run of the packet 066 worktree (`7c40ad963a40`). The check of running containers went out in the same batch as the clean. Packet 066 must rerun that `make e2e-dev`.
- The run time of `make e2e-dev` grew by 6.0 minutes on a busy host, above the 5-minute limit of the brief.
- The 3-second observation windows add about 1 minute to each run.
- axe-core finds only a part of the WCAG faults. The scans run as `contributor` only.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
